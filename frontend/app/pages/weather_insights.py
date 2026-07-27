"""
Weather Insights Page View for AquaMind AI.
Displays regional weather forecasts and precipitation accumulation.
"""
import streamlit as st
import datetime
import pandas as pd
import base64
import os
from app.components.layout.page_template import render_base_page
from app.components.cards.metric_card import render_metric_card
from app.state.session_state import session_state, SessionKeys
from app.services import weather_service, api_client


def render_page() -> None:
    """
    Renders the Weather Intelligence view.
    """
    token = session_state.auth_token or ""
    
    # 1. Page Header bootstrapping
    from app.components.layout.image_system import render_split_hero_section
    render_split_hero_section(
        image_filename="weather.png",
        title="Weather Intelligence & Forecasts",
        subtitle="Access real-time climate telemetry, precipitation warnings, thermal profiles, and 7-day agricultural weather forecasting across Rajasthan districts.",
        breadcrumbs=["AquaMind AI", "Weather Insights"],
        badge_text="LIVE CLIMATE TELEMETRY",
        alt_text="Weather Intelligence Banner",
        image_width_ratio=0.46,
        max_height_px=250
    )
    
    # 2. Location Context Selector
    from app.utils.location import render_location_selector
    district_id, selected_name = render_location_selector(token, "weather")
    
    # 3. Fetch current telemetry via live cache
    from app.components.weather.weather_loading import render_weather_skeleton_metrics
    from app.components.weather.weather_error import render_weather_error
    from app.components.weather.weather_card import render_weather_card

    with st.spinner("Fetching current telemetry..."):
        weather_data = weather_service.get_live_weather(district_id, token)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    if weather_data.get("condition") == "Unavailable":
        render_weather_error(message="Weather service unavailable", is_empty=False)
        st.markdown("<br>", unsafe_allow_html=True)
    elif weather_data.get("condition") == "No Data" or weather_data.get("temperature") is None:
        render_weather_error(message="No weather data available.", is_empty=True)
        st.markdown("<br>", unsafe_allow_html=True)
    else:
        render_weather_card(district_name=selected_name, weather_data=weather_data)
        st.markdown("<br><br>", unsafe_allow_html=True)
    
    # 4. Forecast Section Placeholder (Phase 5C Enhancement)
    st.markdown(
        f"<h3 class='section-title flex-align-center gap-sm mb-lg'>"
        f"<i class='lucide lucide-calendar text-accent'></i> 5-Day Weather Forecast"
        f"</h3>",
        unsafe_allow_html=True
    )
    st.markdown(
        """
        <div class="custom-card text-center mb-lg" style="padding: 30px; border: 1px dashed var(--border-color); background-color: transparent;">
            <h4 class="section-title text-accent flex-center gap-sm mb-sm" style="font-size: 1.15rem;">
                <i class="lucide lucide-map-pin"></i> No Data Available
            </h4>
            <p class="text-secondary mb-0" style="font-size: 0.9rem; max-width: 600px; margin-left: auto; margin-right: auto;">
                Multi-day weather forecasting and precipitation accumulation analytics are scheduled for <strong>Phase 5C</strong>.<br>
                This feature requires the implementation of a backend <code>GET /weather/forecast</code> endpoint to serve predictive meteorology data.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )
        
    # Active Climate Warnings
    alerts = weather_data.get("alerts", [])
    if alerts:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown(
            f"<h3 class='section-title flex-align-center gap-sm mb-md text-primary'>"
            f"<i class='lucide lucide-alert-triangle'></i> Active Regional Advisories"
            f"</h3>",
            unsafe_allow_html=True
        )
        for alert in alerts:
            st.warning(f"**Warning Advisory:** {alert}")
