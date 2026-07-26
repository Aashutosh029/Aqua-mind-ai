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


def add_district_boundaries(m: folium.Map, geojson_data: dict, summary_data: list, selected_district_name: str = None):
    """
    Adds district boundaries as the primary Groundwater Status layer to the Folium map.
    District polygons are colored directly according to groundwater category (Healthy=Green, Moderate=Yellow, Deep=Orange, Very Deep=Red).
    Selected district retains an enhanced prominent blue outline and glow.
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
        return get_groundwater_color(raw_status, depth)

    def style_function(feature):
        dtname = feature.get("properties", {}).get("dtname", "")
        norm_dtname = normalize_name(dtname)
        color = get_feature_color(dtname)
        
        # Requirement 7: Enhanced Selected District Highlight (Thicker Blue Outline & Stronger Glow)
        if target_selected_norm and norm_dtname == target_selected_norm:
            return {
                'fillColor': '#3b82f6', # Glowing Accent Blue
                'color': '#1d4ed8',     # Dark Blue Border
                'weight': 4.5,          # Enhanced outline weight
                'fillOpacity': 0.78,     # Stronger opacity
                'dashArray': ''
            }

        return {
            'fillColor': color,
            'color': '#1e293b',
            'weight': 1.5,
            'fillOpacity': 0.50
        }
        
    def highlight_function(feature):
        dtname = feature.get("properties", {}).get("dtname", "")
        norm_dtname = normalize_name(dtname)
        color = get_feature_color(dtname)
        
        if target_selected_norm and norm_dtname == target_selected_norm:
            return {
                'fillColor': '#2563eb',
                'color': '#1e40af',
                'weight': 5.5,
                'fillOpacity': 0.88
            }

        return {
            'fillColor': color,
            'color': '#0f172a',
            'weight': 3,
            'fillOpacity': 0.75
        }

    # Filter out features with null or invalid geometry
    valid_features = []
    for feature in geojson_data.get("features", []):
        geom = feature.get("geometry")
        if not geom:
            continue
        geom_type = geom.get("type", "")
        coords = geom.get("coordinates")
        if not geom_type or not coords or len(coords) == 0:
            continue
        valid_features.append(feature)
        
    geojson_data["features"] = valid_features

    # Groundwater Status FeatureGroup layer
    geojson_layer = folium.GeoJson(
        geojson_data,
        name="Groundwater Status (AquaMind)",
        style_function=style_function,
        highlight_function=highlight_function,
        tooltip=folium.GeoJsonTooltip(
            fields=['dtname'],
            aliases=['District:'],
            labels=True,
            sticky=True
        )
    )
    
    # Attach rich district summary popups to all polygons
    for child in geojson_layer._children.values():
        if hasattr(child, 'feature'):
            dtname = child.feature.get("properties", {}).get("dtname", "")
            item = district_map.get(normalize_name(dtname), {"district_name": dtname})
            popup_html = get_district_summary_popup(item)
            child.add_child(folium.Popup(popup_html, max_width=300))
    
    geojson_layer.add_to(m)
