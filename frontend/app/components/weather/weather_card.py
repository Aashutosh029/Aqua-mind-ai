"""
Weather Card Component for AquaMind AI.
Combines header and metrics into a unified view.
"""
import streamlit as st
from app.components.weather.weather_header import render_weather_header
from app.components.weather.weather_metrics import render_weather_metrics
import datetime

def render_weather_card(district_name: str, weather_data: dict) -> None:
    """Renders the full unified weather card."""
    
    updated_at_raw = weather_data.get("updated_at")
    updated_val = "N/A"
    if updated_at_raw:
        try:
            dt_part = str(updated_at_raw).split(".")[0]
            if "T" in dt_part:
                dt_obj = datetime.datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S")
            else:
                dt_obj = datetime.datetime.strptime(dt_part, "%Y-%m-%d %H:%M:%S")
            updated_val = dt_obj.strftime("%d %b %Y, %H:%M")
        except Exception:
            updated_val = str(updated_at_raw)[:16]

    condition = str(weather_data.get("condition") or "Unavailable")
    icon_code = str(weather_data.get("icon") or "01d")
    
    header_html = render_weather_header(
        district_name=district_name,
        condition=condition,
        icon_code=icon_code,
        updated_val=updated_val,
        return_html=True
    )
    
    metrics_html = render_weather_metrics(weather_data, return_html=True)
    
    full_card_html = f"""
<div class="custom-card" style="padding: 32px;">
{header_html}
<hr style='border: 0; height: 1px; background: rgba(var(--text-primary-rgb), 0.1); margin: 24px 0;'>
{metrics_html}
</div>
"""
    
    st.markdown(full_card_html.replace('\n', ''), unsafe_allow_html=True)
