import streamlit as st
import folium
from streamlit_folium import st_folium
from app.components.maps.map_layers import add_district_boundaries, normalize_name
from app.components.maps.map_markers import add_weather_markers

def render_map_container(geojson_data: dict, summary_data: list, selected_district_name: str = None) -> None:
    """
    Renders the interactive Folium map focused tightly on Rajasthan (65-75% viewport fill),
    dynamically keyed to selected_district to force instant Leaflet canvas refresh on selection change.
    """
    
    # Default center tightly on Rajasthan
    center_lat, center_lon = 26.8, 74.5
    z_start = 7
    
    # GeoJSON Validation
    is_valid_geojson = (
        isinstance(geojson_data, dict) and
        "features" in geojson_data and
        isinstance(geojson_data["features"], list)
    )
    
    # Enforce Single Source of Truth District Lookup
    target_name = normalize_name(selected_district_name) if selected_district_name else "ajmer"
    
    if is_valid_geojson:
        # Helper to calculate average centroid coordinates of feature geometry
        def extract_all_coords(coords):
            flat = []
            if not coords:
                return flat
            if isinstance(coords[0], (int, float)) and len(coords) >= 2:
                return [(coords[1], coords[0])] # lat, lon
            for sub in coords:
                flat.extend(extract_all_coords(sub))
            return flat
            
        # Find feature and center map on selected district centroid
        for feature in geojson_data["features"]:
            dtname = feature.get("properties", {}).get("dtname", "")
            if normalize_name(dtname) == target_name:
                geom = feature.get("geometry")
                if geom and geom.get("type") and geom.get("coordinates"):
                    all_points = extract_all_coords(geom["coordinates"])
                    if all_points:
                        lats = [p[0] for p in all_points]
                        lons = [p[1] for p in all_points]
                        center_lat = sum(lats) / len(lats)
                        center_lon = sum(lons) / len(lons)
                        z_start = 9
                break
                
    # Lock Navigation to Rajasthan Region
    rajasthan_region_bounds = [[20.0, 68.5], [30.5, 78.5]]
    
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=z_start,
        min_zoom=6,
        max_zoom=12,
        tiles="cartodbpositron",
        max_bounds=True
    )
    
    # Restrict panning bounds to Rajasthan region
    m.fit_bounds(rajasthan_region_bounds)
    
    # Add layers with safe wrappers
    if is_valid_geojson:
        try:
            add_district_boundaries(m, geojson_data, summary_data, selected_district_name)
        except Exception as e:
            st.warning("Failed to render district boundaries.")
            import logging
            logging.getLogger("aquamind").error(f"Folium boundary error: {e}")
        
    if summary_data or is_valid_geojson:
        try:
            add_weather_markers(m, summary_data, selected_district_name, geojson_data=geojson_data)
        except Exception as e:
            st.warning("Failed to render weather markers.")
            
    # Layer control
    folium.LayerControl().add_to(m)
    
    # Dynamic Keying: Dynamic key forces streamlit_folium to re-render Leaflet canvas whenever selected_district changes!
    dynamic_map_key = f"aquamind_map_{target_name}"
    
    # Render with streamlit-folium
    st_folium(
        m, 
        width="100%", 
        height=580, 
        returned_objects=[], 
        use_container_width=True, 
        key=dynamic_map_key
    )
