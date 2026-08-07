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
    Renders ONLY ONE active marker for the currently selected district to eliminate map clutter.
    District polygons provide full continuous groundwater visualization; the single marker highlights active selection.
    """
    marker_fg = folium.FeatureGroup(name='Active District Location', show=True)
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

    # Render ONLY ONE active marker for the selected district (Task 4 & 6: White pin with blue center dot and district label)
    if lat and lon:
        disp_name = selected_item.get('district_name') or selected_district_name or "Ajmer"
        html_popup = get_weather_popup(selected_item)
        popup = folium.Popup(html_popup, max_width=320, show=True)
        
        # Custom HTML DivIcon matching the reference screenshot:
        # A white location pin with blue center dot and crisp label
        marker_html = f"""
        <div style="text-align: center; pointer-events: auto;">
            <div style="font-size: 13px; font-weight: 700; color: #ffffff; text-shadow: 0px 1px 4px rgba(0,0,0,0.9); margin-bottom: 2px; font-family: system-ui, sans-serif;">{disp_name}</div>
            <div style="display: inline-flex; align-items: center; justify-content: center; width: 34px; height: 34px; background: #ffffff; border-radius: 50% 50% 50% 0; transform: rotate(-45deg); box-shadow: 0 4px 10px rgba(0,0,0,0.5); border: 2px solid #2563eb;">
                <div style="width: 12px; height: 12px; background: #2563eb; border-radius: 50%; transform: rotate(45deg);"></div>
            </div>
        </div>
        """
        icon = folium.DivIcon(html=marker_html, icon_size=(100, 60), icon_anchor=(50, 60))
        
        folium.Marker(
            location=[lat, lon],
            popup=popup,
            tooltip=folium.Tooltip(f"📍 {disp_name} (Active Focus)", sticky=False),
            icon=icon,
            opacity=1.0,
            z_index_offset=1000
        ).add_to(marker_fg)

    marker_fg.add_to(m)
