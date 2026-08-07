import streamlit as st
import folium
from streamlit_folium import st_folium
from app.components.maps.map_layers import add_district_boundaries, normalize_name
from app.components.maps.map_markers import add_weather_markers, add_groundwater_station_markers

def render_map_container(geojson_data: dict, summary_data: list, selected_district_name: str = None, view_mode: str = "depth") -> None:
    """
    Renders the interactive Folium map focused tightly on Rajasthan (65-75% viewport fill),
    styled to match official CGWB / NWDP GIS groundwater telemetry maps with station markers & clustering.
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
            # Task 1 & 9: Adds hollow district boundaries in Depth View, or risk polygon choropleth in Risk View
            add_district_boundaries(m, geojson_data, summary_data, selected_district_name, view_mode=view_mode)
        except Exception as e:
            st.warning("Unable to render district boundaries. Please refresh the page.")
            import logging
            logging.getLogger("aquamind").error(f"Folium boundary error: {e}")
        
    if summary_data or is_valid_geojson:
        try:
            # Tasks 2, 3, 4, 5 & 10: In Groundwater Depth View, render clustered station markers
            if view_mode != "risk":
                add_groundwater_station_markers(m, summary_data, selected_district_name, geojson_data=geojson_data)
            
            # Active focus pin for selected district
            add_weather_markers(m, summary_data, selected_district_name, geojson_data=geojson_data)
        except Exception as e:
            st.warning("Unable to render station location markers. Please refresh the page.")
            import logging
            logging.getLogger("aquamind").error(f"Station marker error: {e}")
            
    # Add Professional GIS Title Overlay (Top Right)
    title_html = """
    <div style="position: fixed; top: 15px; right: 20px; z-index: 9999; background: rgba(15, 23, 42, 0.88); color: #f8fafc; padding: 10px 16px; border-radius: 8px; border: 1.5px solid #FFD400; box-shadow: 0 4px 16px rgba(0,0,0,0.3); font-family: system-ui, sans-serif;">
        <h4 style="margin: 0; font-size: 1rem; color: #10b981; font-weight: 700;">Groundwater Telemetry Monitoring Stations (2021–25)</h4>
        <span style="font-size: 0.78rem; color: #94a3b8; font-weight: 600;">AquaMind AI — National Water Data Portal (NWDP / CGWB)</span>
    </div>
    """
    m.get_root().html.add_child(folium.Element(title_html))

    # Add Floating GIS Bottom-Right Legend Overlay
    if view_mode == "risk":
        # TASK 9: RDSE Groundwater Risk Scale Legend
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
        # TASK 8 & 10: Continuous Hydrogeological Color Scale Legend
        legend_html = """
        <div style="position: fixed; bottom: 25px; right: 20px; z-index: 9999; background: rgba(15, 23, 42, 0.92); color: #f8fafc; padding: 12px 16px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.15); box-shadow: 0 4px 16px rgba(0,0,0,0.4); font-family: system-ui, sans-serif; font-size: 0.8rem; min-width: 230px;">
            <strong style="color: #38bdf8; display: block; margin-bottom: 6px; font-size: 0.85rem;">Groundwater Observation Network (Rajasthan)</strong>
            
            <div style="height: 10px; border-radius: 4px; margin-bottom: 8px; background: linear-gradient(to right, #2166ac, #67a9cf, #d1e5f0, #fee090, #fc8d59, #d73027, #7f0000); border: 1px solid rgba(255,255,255,0.3);"></div>

            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 3px;"><span style="width: 12px; height: 12px; background: #2166ac; border-radius: 50%; display: inline-block; border: 1px solid #fff;"></span> 0–10 m (Very Shallow)</div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 3px;"><span style="width: 12px; height: 12px; background: #67a9cf; border-radius: 50%; display: inline-block; border: 1px solid #fff;"></span> 10–20 m (Shallow)</div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 3px;"><span style="width: 12px; height: 12px; background: #d1e5f0; border-radius: 50%; display: inline-block; border: 1px solid #fff;"></span> 20–30 m (Moderate)</div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 3px;"><span style="width: 12px; height: 12px; background: #fee090; border-radius: 50%; display: inline-block; border: 1px solid #fff;"></span> 30–40 m (Moderately Deep)</div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 3px;"><span style="width: 12px; height: 12px; background: #fc8d59; border-radius: 50%; display: inline-block; border: 1px solid #fff;"></span> 40–50 m (Deep)</div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 3px;"><span style="width: 12px; height: 12px; background: #d73027; border-radius: 50%; display: inline-block; border: 1px solid #fff;"></span> 50–60 m (Very Deep)</div>
            <div style="display: flex; align-items: center; gap: 8px;"><span style="width: 12px; height: 12px; background: #7f0000; border-radius: 50%; display: inline-block; border: 1px solid #fff;"></span> &gt;60 m (Critical)</div>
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
