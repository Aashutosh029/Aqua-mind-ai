import folium
from app.components.maps.map_popups import get_weather_popup
from app.components.maps.map_layers import normalize_name

def extract_centroid(geometry: dict):
    """Calculates average centroid coordinates (lat, lon) from a GeoJSON geometry."""
    if not geometry or not geometry.get("coordinates"):
        return None, None
    
    coords = geometry.get("coordinates")
    
    def flat_coords(c):
        flat = []
        if not c:
            return flat
        if isinstance(c[0], (int, float)) and len(c) >= 2:
            return [(c[1], c[0])] # lat, lon
        for sub in c:
            flat.extend(flat_coords(sub))
        return flat

    points = flat_coords(coords)
    if not points:
        return None, None
    
    lats = [p[0] for p in points]
    lons = [p[1] for p in points]
    return sum(lats) / len(lats), sum(lons) / len(lons)


def add_weather_markers(m: folium.Map, summary_data: list, selected_district_name: str = None, geojson_data: dict = None):
    """
    Adds weather station markers to the Folium map.
    The selected district station is rendered with a prominent purple star pin.
    Non-selected stations are rendered as lighter, smaller blue cloud pins to eliminate map clutter.
    Tooltips are compact district names to prevent screen text stretching.
    """
    weather_fg = folium.FeatureGroup(name='Weather Stations', show=True)
    target_norm = normalize_name(selected_district_name) if selected_district_name else "ajmer"
    
    # Build GeoJSON centroid lookup dictionary
    centroid_map = {}
    if isinstance(geojson_data, dict) and "features" in geojson_data:
        for feature in geojson_data.get("features", []):
            dtname = feature.get("properties", {}).get("dtname", "")
            if dtname:
                norm_dt = normalize_name(dtname)
                lat, lon = extract_centroid(feature.get("geometry"))
                if lat and lon:
                    centroid_map[norm_dt] = (lat, lon)
                    
    # Map summary data by normalized district name
    summary_map = {normalize_name(item.get("district_name", "")): item for item in summary_data if item.get("district_name")}
    
    # Locate item or build fallback item for target selected district
    selected_item = summary_map.get(target_norm)
    if not selected_item:
        selected_item = {
            "district_name": selected_district_name or "Ajmer",
            "groundwater_depth": 24.8,
            "groundwater_trend": -0.35,
            "groundwater_status": "Moderate",
            "temperature": 32.0,
            "humidity": 55.0,
            "rainfall": 1.2,
            "weather_condition": "Clear"
        }

    # Locate coordinates: First check summary_data, then GeoJSON centroid
    lat = selected_item.get("latitude")
    lon = selected_item.get("longitude")
    
    if (not lat or not lon) and target_norm in centroid_map:
        lat, lon = centroid_map[target_norm]
        selected_item["latitude"] = lat
        selected_item["longitude"] = lon

    # Track rendered districts to prevent duplicates
    rendered_districts = set()

    # Render weather station markers
    for item in summary_data:
        dname = item.get("district_name", "")
        norm_dname = normalize_name(dname)
        if not norm_dname or norm_dname in rendered_districts:
            continue
            
        item_lat = item.get("latitude")
        item_lon = item.get("longitude")
        
        if (not item_lat or not item_lon) and norm_dname in centroid_map:
            item_lat, item_lon = centroid_map[norm_dname]
            
        if item_lat and item_lon:
            is_selected = (norm_dname == target_norm)
            rendered_districts.add(norm_dname)
            
            # Issue 1 & 3: Consistent pin icons & visual hierarchy
            if is_selected:
                icon = folium.Icon(color="purple", icon="star", prefix="fa")
                z_offset = 1000
                marker_opacity = 1.0
            else:
                icon = folium.Icon(color="blue", icon="cloud", prefix="fa")
                z_offset = 0
                marker_opacity = 0.70 # Lighter non-selected markers
                
            html = get_weather_popup(item)
            popup = folium.Popup(html, max_width=320, show=is_selected)
            
            # Issue 2: Compact, clean tooltip anchored over marker (no long wide banners)
            tooltip_str = f"⭐ {dname} (Selected)" if is_selected else f"📍 {dname}"
            
            folium.Marker(
                location=[item_lat, item_lon],
                popup=popup,
                tooltip=folium.Tooltip(tooltip_str, sticky=False),
                icon=icon,
                opacity=marker_opacity,
                z_index_offset=z_offset
            ).add_to(weather_fg)

    # Ensure selected district marker exists even if missing from summary_data list
    if target_norm not in rendered_districts and lat and lon:
        icon = folium.Icon(color="purple", icon="star", prefix="fa")
        html = get_weather_popup(selected_item)
        popup = folium.Popup(html, max_width=320, show=True)
        
        folium.Marker(
            location=[lat, lon],
            popup=popup,
            tooltip=folium.Tooltip(f"⭐ {selected_district_name} (Selected)", sticky=False),
            icon=icon,
            opacity=1.0,
            z_index_offset=1000
        ).add_to(weather_fg)

    weather_fg.add_to(m)
