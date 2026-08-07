import streamlit as st
import folium
from streamlit_folium import st_folium
from app.components.maps.map_layers import add_district_boundaries, add_tehsil_boundaries, add_district_labels, normalize_name
from app.components.maps.map_markers import add_weather_markers, add_groundwater_station_markers

def render_map_container(
    geojson_data: dict, 
    summary_data: list, 
    selected_district_name: str = None, 
    show_stations: bool = True,
    show_risk_overlay: bool = False,
    show_tehsil: bool = False,
    show_labels: bool = False
) -> None:
    """
    Renders the unified interactive Folium map focused tightly on Rajasthan (65-75% viewport fill),
    styled to match official CGWB / NRSC / ArcGIS decision-support GIS dashboards.
    Permanent Groundwater Depth baseline + optional interactive Layer Control overlays.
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
                
    # Lock Navigation & Natural Framing to Rajasthan Region (Refinement #6)
    rajasthan_region_bounds = [[23.0, 69.5], [30.2, 78.2]]
    
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=z_start,
        min_zoom=6,
        max_zoom=12,
        tiles="CartoDB positron",
        max_bounds=True,
        prefer_canvas=True
    )
    
    # Restrict panning bounds to Rajasthan region with clean framing padding
    m.fit_bounds(rajasthan_region_bounds, padding=(30, 30))
    
    # 1. BASE LAYER: Neutral District Boundaries & Gold Selected Focus Outline (Phase 6)
    if is_valid_geojson:
        try:
            add_district_boundaries(m, geojson_data, summary_data, selected_district_name)
        except Exception as e:
            import logging
            logging.getLogger("aquamind").error(f"Folium boundary error: {e}")

    # 2. OVERLAY LAYER: Tehsil Boundary Lines (Optional)
    if show_tehsil and is_valid_geojson:
        try:
            add_tehsil_boundaries(m, tehsil_geojson=None)
        except Exception as e:
            import logging
            logging.getLogger("aquamind").error(f"Tehsil boundary error: {e}")

    # 3. OVERLAY LAYER: District Name Text Labels (Optional - Phase 8)
    if show_labels and is_valid_geojson:
        try:
            add_district_labels(m, geojson_data)
        except Exception as e:
            import logging
            logging.getLogger("aquamind").error(f"District label error: {e}")
        
    # 4. OVERLAY LAYER: Telemetry Stations & RDSE Risk Halo Rings (Optional - Phase 2 & 5)
    if summary_data or is_valid_geojson:
        try:
            if show_stations:
                add_groundwater_station_markers(
                    m, 
                    summary_data, 
                    selected_district_name, 
                    geojson_data=geojson_data, 
                    show_risk_overlay=show_risk_overlay
                )
            
            # Active focus pin for selected district (Rendered above stations via z_index_offset=2000 per Refinement #1)
            add_weather_markers(m, summary_data, selected_district_name, geojson_data=geojson_data)
        except Exception as e:
            st.warning("Unable to render station location markers. Please refresh the page.")
            import logging
            logging.getLogger("aquamind").error(f"Station marker error: {e}")
            
    # Refinement #7: Professional Telemetry Status Counter Badge Overlay (Top Right)
    title_html = """
    <div style="position: fixed; top: 15px; right: 20px; z-index: 9999; background: rgba(15, 23, 42, 0.92); color: #f8fafc; padding: 10px 16px; border-radius: 8px; border: 1.5px solid #FFD400; box-shadow: 0 4px 16px rgba(0,0,0,0.4); font-family: system-ui, sans-serif;">
        <h4 style="margin: 0; font-size: 0.95rem; color: #10b981; font-weight: 700;">📡 Groundwater Telemetry Network</h4>
        <div style="font-size: 0.76rem; color: #cbd5e1; margin-top: 4px; display: flex; align-items: center; gap: 12px; font-weight: 600;">
            <span><b style="color:#38bdf8;">954</b> Stations</span>
            <span><b style="color:#38bdf8;">32</b> Districts</span>
            <span><b style="color:#34d399;">NWDP / CGWB Telemetry</b></span>
        </div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(title_html))

    # Refinement #5 & #9: Single Integrated GIS Legend Overlay (Bottom Right)
    risk_legend_section = """
        <div style="margin-top: 10px; padding-top: 8px; border-top: 1px dashed rgba(255,255,255,0.2);">
            <strong style="color: #34d399; display: block; margin-bottom: 5px; font-size: 0.8rem;">Outer Halo: RDSE Aquifer Risk</strong>
            <div style="display: flex; flex-wrap: wrap; gap: 6px; font-size: 0.75rem;">
                <span style="display: flex; align-items: center; gap: 4px;"><span style="width: 10px; height: 10px; border: 1.8px solid #10b981; background: rgba(16,185,129,0.15); border-radius: 50%; display: inline-block;"></span> Healthy</span>
                <span style="display: flex; align-items: center; gap: 4px;"><span style="width: 10px; height: 10px; border: 1.8px solid #34d399; background: rgba(52,211,153,0.15); border-radius: 50%; display: inline-block;"></span> Safe</span>
                <span style="display: flex; align-items: center; gap: 4px;"><span style="width: 10px; height: 10px; border: 1.8px solid #facc15; background: rgba(250,204,21,0.15); border-radius: 50%; display: inline-block;"></span> Moderate</span>
                <span style="display: flex; align-items: center; gap: 4px;"><span style="width: 10px; height: 10px; border: 1.8px solid #fb923c; background: rgba(251,146,60,0.15); border-radius: 50%; display: inline-block;"></span> Semi-Critical</span>
                <span style="display: flex; align-items: center; gap: 4px;"><span style="width: 10px; height: 10px; border: 1.8px solid #ef4444; background: rgba(239,68,68,0.15); border-radius: 50%; display: inline-block;"></span> Critical</span>
                <span style="display: flex; align-items: center; gap: 4px;"><span style="width: 10px; height: 10px; border: 1.8px solid #dc2626; background: rgba(220,38,38,0.15); border-radius: 50%; display: inline-block;"></span> Over-Exploited</span>
                <span style="display: flex; align-items: center; gap: 4px;"><span style="width: 10px; height: 10px; border: 1.8px solid #7e22ce; background: rgba(126,34,206,0.15); border-radius: 50%; display: inline-block;"></span> Extreme Stress</span>
            </div>
        </div>
    """ if show_risk_overlay else ""

    integrated_legend_html = f"""
    <div style="position: fixed; bottom: 25px; right: 20px; z-index: 9999; background: rgba(15, 23, 42, 0.94); color: #f8fafc; padding: 12px 16px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.15); box-shadow: 0 4px 16px rgba(0,0,0,0.4); font-family: system-ui, sans-serif; font-size: 0.8rem; max-width: 280px;">
        <strong style="color: #38bdf8; display: block; margin-bottom: 6px; font-size: 0.85rem; border-bottom: 1px solid rgba(255,255,255,0.15); padding-bottom: 4px;">Groundwater Telemetry Network</strong>
        
        <div style="margin-bottom: 6px;">
            <span style="color: #cbd5e1; display: block; font-size: 0.76rem; margin-bottom: 4px;">Marker Color: Observed Groundwater Depth (m bgl)</span>
            <div style="height: 10px; border-radius: 4px; background: linear-gradient(to right, #08306b 0%, #2171b5 14%, #6baed6 28%, #c6dbef 42%, #fee08b 57%, #fdae61 71%, #f46d43 85%, #a50026 100%); border: 1px solid rgba(255,255,255,0.3); margin-bottom: 4px;"></div>
            <div style="display: flex; justify-content: space-between; font-size: 0.70rem; color: #94a3b8; font-weight: 600;">
                <span>0m</span>
                <span>20m</span>
                <span>40m</span>
                <span>60m</span>
                <span>70m+</span>
            </div>
        </div>

        {risk_legend_section}
    </div>
    """
    m.get_root().html.add_child(folium.Element(integrated_legend_html))

    # Layer control
    folium.LayerControl().add_to(m)
    
    # Dynamic Keying: Dynamic key forces streamlit_folium to re-render Leaflet canvas whenever controls change
    dynamic_map_key = f"aquamind_map_{target_name}_{show_stations}_{show_risk_overlay}_{show_tehsil}_{show_labels}"
    
    # Render with streamlit-folium
    st_folium(
        m, 
        width="100%", 
        height=700, 
        returned_objects=[], 
        use_container_width=True, 
        key=dynamic_map_key
    )

