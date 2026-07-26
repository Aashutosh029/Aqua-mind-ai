"""
Weather Metrics Component for AquaMind AI.
Displays a comprehensive grid of weather telemetry fields.
"""
import streamlit as st
from app.components.cards.metric_card import render_metric_card

def render_weather_metrics(weather_data: dict, return_html: bool = False) -> str:
    """Renders the grid of weather telemetry metrics."""
    
    # Safely extract values
    temp = weather_data.get("temperature")
    feels_like = weather_data.get("feels_like")
    hum = weather_data.get("humidity")
    press = weather_data.get("pressure")
    wind = weather_data.get("wind_speed")
    wind_unit = weather_data.get("wind_unit") or "m/s"
    rain = weather_data.get("rainfall")
    vis = weather_data.get("visibility")
    cloud = weather_data.get("cloud_cover")
    
    # Format for display (ensuring -- for None)
    temp_val = f"{temp:.1f} °C" if temp is not None else "--"
    feels_like_val = f"{feels_like:.1f} °C" if feels_like is not None else "--"
    hum_val = f"{hum:.1f} %" if hum is not None else "--"
    press_val = f"{press:.0f} hPa" if press is not None else "--"
    wind_val = f"{wind:.1f} {wind_unit}" if wind is not None else "--"
    rain_val = f"{rain:.1f} mm" if rain is not None else "--"
    vis_val = f"{vis:.1f} km" if vis is not None else "--"
    cloud_val = f"{cloud:.0f} %" if cloud is not None else "--"
    
    # Row 1
    m1 = render_metric_card("Temperature", temp_val, icon_class="lucide-thermometer", return_html=True)
    m2 = render_metric_card("Feels Like", feels_like_val, help_text="Human perception of temperature.", icon_class="lucide-user", return_html=True)
    m3 = render_metric_card("Humidity", hum_val, icon_class="lucide-droplets", return_html=True)
    m4 = render_metric_card("Rainfall", rain_val, icon_class="lucide-cloud-rain", return_html=True)
    
    # Row 2
    m5 = render_metric_card("Wind Velocity", wind_val, icon_class="lucide-wind", return_html=True)
    m6 = render_metric_card("Pressure", press_val, icon_class="lucide-gauge", return_html=True)
    m7 = render_metric_card("Visibility", vis_val, icon_class="lucide-eye", return_html=True)
    m8 = render_metric_card("Cloud Cover", cloud_val, icon_class="lucide-cloud", return_html=True)
    
    grid_html = f"""
    <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 16px;">
        {m1}{m2}{m3}{m4}
    </div>
    <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px;">
        {m5}{m6}{m7}{m8}
    </div>
    """
    
    if return_html:
        return grid_html
    st.markdown(grid_html.replace('\n', ''), unsafe_allow_html=True)
    return ""
