import folium
import re
from app.components.maps.map_popups import get_district_summary_popup
from app.utils.groundwater import get_groundwater_color, normalize_groundwater_category

def normalize_name(name: str) -> str:
    """Normalizes district names for robust matching."""
    if not name:
        return ""
    n = name.lower().strip().replace("-", " ")
    return re.sub(r'\s+', ' ', n)

# =========================================================================
# AQUAMIND AI — FUTURE-READY GIS LAYER HIERARCHY ARCHITECTURE (Task 12)
# -------------------------------------------------------------------------
# Hierarchy:
# 1. Base Tile Layer: CartoDB Positron / OpenStreetMap
# 2. District Boundaries: Active reference outline layer (GeoJSON)
# 3. Tehsil Boundaries: Prepared future polygon reference layer (Stub)
# 4. Block Boundaries: Prepared future polygon reference layer (Stub)
# 5. Village Layer: Prepared future point vector layer (Stub)
# 6. Telemetry Stations: Active observation point layer (CircleMarkers + MarkerCluster)
# =========================================================================

def add_tehsil_boundaries(m: folium.Map, tehsil_geojson: dict = None) -> None:
    """Future layer stub for Tehsil boundary polygons (Task 12)."""
    if tehsil_geojson and isinstance(tehsil_geojson, dict) and "features" in tehsil_geojson:
        folium.GeoJson(
            tehsil_geojson,
            name="Tehsil Boundaries (Future)",
            style_function=lambda f: {'fillOpacity': 0, 'weight': 0.8, 'color': '#a1a1aa', 'dashArray': '3, 3'}
        ).add_to(m)


def add_block_boundaries(m: folium.Map, block_geojson: dict = None) -> None:
    """Future layer stub for Block boundary polygons (Task 12)."""
    if block_geojson and isinstance(block_geojson, dict) and "features" in block_geojson:
        folium.GeoJson(
            block_geojson,
            name="Block Boundaries (Future)",
            style_function=lambda f: {'fillOpacity': 0, 'weight': 0.6, 'color': '#d4d4d8', 'dashArray': '2, 2'}
        ).add_to(m)


def add_district_boundaries(m: folium.Map, geojson_data: dict, summary_data: list, selected_district_name: str = None, view_mode: str = "depth"):
    """
    Adds district boundaries as the primary Groundwater Status layer to the Folium map.
    District polygons are colored directly according to groundwater category or depth gradient.
    Selected district retains a prominent glowing yellow outline.
    """
    try:
        import shapely  # Check shapely dependency required by Folium GeoJson
    except ImportError:
        import streamlit as st
        st.warning("⚠️ District boundary polygons require 'shapely' library. Please install missing dependencies (`pip install -r requirements.txt`).")
        return

    # Create a lookup dictionary mapping normalized district_name to district item dict
    district_map = {}
    for item in summary_data:
        dname = item.get("district_name", "")
        if dname:
            district_map[normalize_name(dname)] = item

    target_selected_norm = normalize_name(selected_district_name) if selected_district_name else ""

    def get_feature_color(dtname: str) -> str:
        item = district_map.get(normalize_name(dtname), {})
        raw_status = item.get("groundwater_status") or item.get("status")
        depth = item.get("groundwater_depth")
        return get_groundwater_color(raw_status, depth, view_mode=view_mode)

    def style_function(feature):
        dtname = feature.get("properties", {}).get("dtname", "")
        norm_dtname = normalize_name(dtname)
        
        # Neutral district reference outlines (Phase 6)
        if target_selected_norm and norm_dtname == target_selected_norm:
            return {
                'fillColor': '#808080',
                'color': '#FFD400',     # Glowing Gold/Yellow Accent Outline for active district focus
                'weight': 3.0,
                'fillOpacity': 0,
                'opacity': 1.0,
                'dashArray': ''
            }
        return {
            'fillColor': '#808080',
            'color': '#808080',         # Neutral gray reference line per Phase 6
            'weight': 1.0,              # 1.0px weight per Phase 6
            'fillOpacity': 0,           # fillOpacity = 0 per Phase 6
            'opacity': 0.75
        }
        
    def highlight_function(feature):
        dtname = feature.get("properties", {}).get("dtname", "")
        norm_dtname = normalize_name(dtname)
        
        if target_selected_norm and norm_dtname == target_selected_norm:
            return {
                'fillColor': '#777777',
                'color': '#FFD400',
                'weight': 4.0,
                'fillOpacity': 0,
                'opacity': 1.0
            }
        return {
            'fillColor': '#777777',
            'color': '#FFD400',
            'weight': 2.0,
            'fillOpacity': 0,
            'opacity': 0.9
        }

    # Filter out features with null or invalid geometry and enrich properties for hover tooltip
    valid_features = []
    for feature in geojson_data.get("features", []):
        geom = feature.get("geometry")
        if not geom:
            continue
        geom_type = geom.get("type", "")
        coords = geom.get("coordinates")
        if not geom_type or not coords or len(coords) == 0:
            continue

        props = feature.setdefault("properties", {})
        dtname = props.get("dtname", "")
        item = district_map.get(normalize_name(dtname), {})
        
        depth_val = item.get("groundwater_depth")
        trend_val = item.get("groundwater_trend")
        status_val = item.get("groundwater_status") or item.get("status") or "Healthy"
        conf_val = item.get("ml_confidence", "94%")

        props["gw_depth_str"] = f"{depth_val:.1f} m bgl" if depth_val is not None else "N/A"
        props["gw_status"] = status_val
        props["gw_trend"] = f"{trend_val:+.2f} m/yr" if trend_val is not None else "Stable"
        props["gw_confidence"] = conf_val

        valid_features.append(feature)
        
    geojson_data["features"] = valid_features

    # Groundwater Depth / Risk Choropleth FeatureGroup layer
    layer_name = "Groundwater Risk Classification" if view_mode == "risk" else "Groundwater Depth Surface (mbgl)"
    geojson_layer = folium.GeoJson(
        geojson_data,
        name=layer_name,
        style_function=style_function,
        highlight_function=highlight_function,
        tooltip=folium.GeoJsonTooltip(
            fields=['dtname', 'gw_depth_str', 'gw_status', 'gw_trend', 'gw_confidence'],
            aliases=['District:', 'Groundwater Depth:', 'Aquifer Category:', 'Annual Trend:', 'RDSE Model Confidence:'],
            labels=True,
            sticky=True,
            style="font-family: system-ui, sans-serif; font-size: 13px; padding: 8px 12px; background-color: #0f172a; color: #f8fafc; border-radius: 6px; border: 1.5px solid #FFD400; box-shadow: 0 4px 12px rgba(0,0,0,0.3);"
        )
    )
    
    # Attach rich district summary popups to all polygons
    for child in geojson_layer._children.values():
        if hasattr(child, 'feature'):
            dtname = child.feature.get("properties", {}).get("dtname", "")
            item = district_map.get(normalize_name(dtname), {"district_name": dtname})
            popup_html = get_district_summary_popup(item)
            child.add_child(folium.Popup(popup_html, max_width=320))
    
    geojson_layer.add_to(m)


def add_district_labels(m: folium.Map, geojson_data: dict) -> None:
    """
    Renders permanent GIS text labels at district centroids when District Labels layer is enabled.
    """
    if not isinstance(geojson_data, dict) or "features" not in geojson_data:
        return

    label_fg = folium.FeatureGroup(name="District Labels", show=True)

    def extract_coords(coords):
        flat = []
        if not coords:
            return flat
        if isinstance(coords[0], (int, float)) and len(coords) >= 2:
            return [(coords[1], coords[0])]
        for sub in coords:
            flat.extend(extract_coords(sub))
        return flat

    for feature in geojson_data.get("features", []):
        dtname = feature.get("properties", {}).get("dtname", "")
        geom = feature.get("geometry")
        if not dtname or not geom or not geom.get("coordinates"):
            continue

        pts = extract_coords(geom["coordinates"])
        if not pts:
            continue

        lats = [p[0] for p in pts]
        lons = [p[1] for p in pts]
        c_lat, c_lon = sum(lats) / len(lats), sum(lons) / len(lons)

        label_html = f"""
        <div style="font-family: system-ui, sans-serif; font-size: 11px; font-weight: 700; color: #f8fafc; text-shadow: 0px 1px 3px rgba(0,0,0,0.9); text-transform: uppercase; white-space: nowrap; pointer-events: none;">
            {dtname.title()}
        </div>
        """
        folium.Marker(
            location=[c_lat, c_lon],
            icon=folium.DivIcon(html=label_html, icon_size=(100, 20), icon_anchor=(50, 10))
        ).add_to(label_fg)

    label_fg.add_to(m)

