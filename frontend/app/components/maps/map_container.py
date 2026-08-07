import streamlit as st
import folium
from streamlit_folium import st_folium
from app.components.maps.map_layers import add_district_boundaries, normalize_name
from app.components.maps.map_markers import add_weather_markers

def render_map_container(geojson_data: dict, summary_data: list, selected_district_name: str = None, view_mode: str = "depth") -> None:
    """
    Renders the interactive Folium map focused tightly on Rajasthan (65-75% viewport fill),
    styled to match official CGWB / NRSC GIS groundwater maps with light Positron basemap.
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
                        z_start = 8.5
                break
                
    # Lock Navigation to Rajasthan Region
    rajasthan_region_bounds = [[20.0, 68.5], [30.5, 78.5]]
    
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=z_start,
        min_zoom=6,
        max_zoom=12,
        tiles="CartoDB positron",
        max_bounds=True
    )
    
    # Restrict panning bounds to Rajasthan region
    m.fit_bounds(rajasthan_region_bounds)
    
    # Add layers with safe wrappers
    if is_valid_geojson:
        try:
            add_district_boundaries(m, geojson_data, summary_data, selected_district_name, view_mode=view_mode)
        except Exception as e:
            st.warning("Unable to render district boundaries. Please refresh the page.")
            import logging
            logging.getLogger("aquamind").error(f"Folium boundary error: {e}")
        
    if summary_data or is_valid_geojson:
        try:
            add_weather_markers(m, summary_data, selected_district_name, geojson_data=geojson_data)
        except Exception as e:
            st.warning("Unable to render active district location. Please refresh the page.")
            
    # Add Professional GIS Title Overlay (Top Right)
    title_html = """
    <div style="position: fixed; top: 15px; right: 20px; z-index: 9999; background: rgba(15, 23, 42, 0.88); color: #f8fafc; padding: 10px 16px; border-radius: 8px; border: 1.5px solid #FFD400; box-shadow: 0 4px 16px rgba(0,0,0,0.3); font-family: system-ui, sans-serif;">
        <h4 style="margin: 0; font-size: 1rem; color: #10b981; font-weight: 700;">Groundwater Depth to Water Level (2024–25)</h4>
        <span style="font-size: 0.78rem; color: #94a3b8; font-weight: 600;">AquaMind AI — Rajasthan Agricultural Decision Support System</span>
    </div>
    """
    m.get_root().html.add_child(folium.Element(title_html))

    # Add Floating GIS Bottom-Right Legend Overlay
    if view_mode == "risk":
        legend_html = """
        <div style="position: fixed; bottom: 25px; right: 20px; z-index: 9999; background: rgba(15, 23, 42, 0.92); color: #f8fafc; padding: 12px 16px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.15); box-shadow: 0 4px 16px rgba(0,0,0,0.4); font-family: system-ui, sans-serif; font-size: 0.8rem; min-width: 190px;">
            <strong style="color: #38bdf8; display: block; margin-bottom: 8px; font-size: 0.85rem;">RDSE Groundwater Risk Scale</strong>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;"><span style="width: 14px; height: 14px; background: #1d4ed8; border-radius: 3px; display: inline-block;"></span> 🔵 Healthy (&le; 8m)</div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;"><span style="width: 14px; height: 14px; background: #10b981; border-radius: 3px; display: inline-block;"></span> 🟢 Safe (8–15m)</div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;"><span style="width: 14px; height: 14px; background: #facc15; border-radius: 3px; display: inline-block;"></span> 🟡 Moderate (15–22m)</div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;"><span style="width: 14px; height: 14px; background: #fb923c; border-radius: 3px; display: inline-block;"></span> 🟠 Semi-Critical (22–30m)</div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;"><span style="width: 14px; height: 14px; background: #ef4444; border-radius: 3px; display: inline-block;"></span> 🔴 Critical (30–40m)</div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;"><span style="width: 14px; height: 14px; background: #dc2626; border-radius: 3px; display: inline-block;"></span> 🟥 Over-Exploited (40–55m)</div>
            <div style="display: flex; align-items: center; gap: 8px;"><span style="width: 14px; height: 14px; background: #7e22ce; border-radius: 3px; display: inline-block;"></span> 🟣 Extreme Stress (&gt; 55m)</div>
        </div>
        """
    else:
        legend_html = """
        <div style="position: fixed; bottom: 25px; right: 20px; z-index: 9999; background: rgba(15, 23, 42, 0.92); color: #f8fafc; padding: 12px 16px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.15); box-shadow: 0 4px 16px rgba(0,0,0,0.4); font-family: system-ui, sans-serif; font-size: 0.8rem; min-width: 180px;">
            <strong style="color: #38bdf8; display: block; margin-bottom: 8px; font-size: 0.85rem;">Groundwater Depth (mbgl)</strong>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;"><span style="width: 14px; height: 14px; background: #00429d; border-radius: 3px; display: inline-block;"></span> 0 – 5 mbgl (Shallow)</div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;"><span style="width: 14px; height: 14px; background: #4791c5; border-radius: 3px; display: inline-block;"></span> 5 – 10 mbgl</div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;"><span style="width: 14px; height: 14px; background: #ffeb59; border-radius: 3px; display: inline-block;"></span> 10 – 15 mbgl</div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;"><span style="width: 14px; height: 14px; background: #ff9e3b; border-radius: 3px; display: inline-block;"></span> 15 – 20 mbgl</div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;"><span style="width: 14px; height: 14px; background: #e83f25; border-radius: 3px; display: inline-block;"></span> 20 – 40 mbgl</div>
            <div style="display: flex; align-items: center; gap: 8px;"><span style="width: 14px; height: 14px; background: #990000; border-radius: 3px; display: inline-block;"></span> 40 – 60+ mbgl (Deep/Critical)</div>
        </div>
        """
    m.get_root().html.add_child(folium.Element(legend_html))

    # Layer control
    folium.LayerControl().add_to(m)
    
    # Dynamic Keying: Dynamic key forces streamlit_folium to re-render Leaflet canvas whenever selected_district or view_mode changes!
    dynamic_map_key = f"aquamind_map_{target_name}_{view_mode}"
    
    # Render with streamlit-folium (Task 7: 700px height)
    st_folium(
        m, 
        width="100%", 
        height=700, 
        returned_objects=[], 
        use_container_width=True, 
        key=dynamic_map_key
    )
