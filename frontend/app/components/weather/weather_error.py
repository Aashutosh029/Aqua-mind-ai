"""
Weather Error Components for AquaMind AI.
"""
import streamlit as st

def render_weather_error(message: str = "Weather unavailable", is_empty: bool = False) -> None:
    """Renders a reusable error or empty state component for weather data."""
    icon = "lucide-cloud-off" if not is_empty else "lucide-inbox"
    sub_message = "Unable to retrieve live telemetry at this moment. Please check your connection or try again later." if not is_empty else "No weather data available for this district."
    color_var = "var(--danger-color)" if not is_empty else "var(--text-secondary)"
    bg_color = "rgba(220, 53, 69, 0.05)" if not is_empty else "rgba(var(--text-primary-rgb), 0.02)"
    border_color = "rgba(220, 53, 69, 0.4)" if not is_empty else "rgba(var(--text-primary-rgb), 0.1)"
    
    st.markdown(
        f"""
        <div class="custom-card" style="padding: 24px; text-align: center; border: 1px dashed {border_color}; background-color: {bg_color}; border-radius: 12px;">
            <div style="color: {color_var}; font-size: 2rem; margin-bottom: 8px;">
                <i class="lucide {icon}"></i>
            </div>
            <h4 style="margin: 0 0 8px 0; font-family: var(--font-display); color: {color_var}; font-size: 1.1rem;">
                {message}
            </h4>
            <p style="margin: 0; font-size: 0.9rem; color: var(--text-secondary);">
                {sub_message}
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )
