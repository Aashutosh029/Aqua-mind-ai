"""
Weather Header Component for AquaMind AI.
Displays district context, last updated time, weather icon, and condition.
"""
import streamlit as st
from typing import Optional
from app.utils.weather_icons import get_weather_icon_url
import textwrap

def render_weather_header(district_name: str, condition: str, icon_code: str, updated_val: str, return_html: bool = False) -> Optional[str]:
    """Renders the top header for weather sections."""
    
    icon_url = get_weather_icon_url(icon_code)
    
    header_html = textwrap.dedent(f"""
    <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 24px;">
        <div>
            <h2 style="margin: 0 0 4px 0; font-family: var(--font-display); color: var(--text-primary); font-size: 2.2rem; display: flex; align-items: center; gap: 12px;">
                <i class="lucide lucide-map-pin" style="color: var(--primary-color);"></i> {district_name}
            </h2>
            <span style="font-size: 0.85rem; font-weight: 500; color: var(--text-secondary); display: flex; align-items: center; gap: 6px;">
                <i class="lucide lucide-clock"></i> Last Updated: {updated_val}
            </span>
        </div>
        <div style="display: flex; align-items: center; gap: 16px; text-align: right;">
            <div>
                <div style="font-size: 1.6rem; font-weight: 700; color: var(--text-primary); text-transform: capitalize; line-height: 1.2;">
                    {condition}
                </div>
                <div style="font-size: 0.85rem; color: var(--text-secondary);">Current Condition</div>
            </div>
            <div style="background-color: rgba(var(--primary-rgb), 0.05); border-radius: 16px; padding: 12px; border: 1px solid rgba(var(--primary-rgb), 0.1);">
                <img src="{icon_url}" style="width: 72px; height: 72px; filter: drop-shadow(0 4px 6px rgba(0,0,0,0.15));" alt="{condition}" />
            </div>
        </div>
    </div>
    """)
    if return_html:
        return header_html
    st.markdown(header_html.replace('\n', ''), unsafe_allow_html=True)
    return None
