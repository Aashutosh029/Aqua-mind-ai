"""
Contextual Back Navigation Button Component for AquaMind AI Frontend.
Renders a sleek, responsive '← Back' navigation button at the top-left of Profile and Settings pages.
Maintains existing AquaMind AI design language and adapts to Light & Dark themes.
"""

import streamlit as st
from app.state.session_state import SessionKeys, SessionStateManager, session_state

# Human-readable labels for back navigation context tooltips
PAGE_TITLE_MAP = {
    "dashboard": "Dashboard",
    "weather_insights": "Weather Analytics",
    "groundwater_analytics": "Groundwater Analytics",
    "interactive_map": "Interactive Map",
    "crop_recommendation": "Crop Recommendation",
    "ai_explanation": "AI Explanation",
    "final_report": "Final Report",
    "reports": "Reports",
}


def inject_back_button_css() -> None:
    """
    Injects global CSS for the contextual Back button to match AquaMind AI UI styling.
    Ensures identical border-radius, font sizing, micro-animations, and theme compliance.
    """
    css = """
    <style>
    /* Contextual Back Button Container */
    div.aquamind-back-btn-wrapper {
        display: flex;
        align-items: center;
        margin-bottom: 16px;
    }

    div.aquamind-back-btn-wrapper div.stButton > button {
        border-radius: 9999px !important;
        border: 1px solid rgba(16, 185, 129, 0.3) !important;
        background-color: rgba(15, 23, 42, 0.6) !important;
        color: #34d399 !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        padding: 6px 18px !important;
        height: 38px !important;
        min-height: 38px !important;
        display: inline-flex !important;
        align-items: center !important;
        gap: 6px !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15) !important;
    }

    div.aquamind-back-btn-wrapper div.stButton > button:hover {
        background-color: rgba(16, 185, 129, 0.2) !important;
        border-color: #10b981 !important;
        color: #6ee7b7 !important;
        box-shadow: 0 0 14px rgba(16, 185, 129, 0.3) !important;
        transform: translateY(-2px) !important;
    }

    /* Light Theme Overrides */
    @media (prefers-color-scheme: light) {
        div.aquamind-back-btn-wrapper div.stButton > button {
            background-color: #ffffff !important;
            border: 1px solid rgba(209, 213, 219, 0.8) !important;
            color: #0f172a !important;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04) !important;
        }

        div.aquamind-back-btn-wrapper div.stButton > button:hover {
            background-color: #f0fdf4 !important;
            border-color: #10b981 !important;
            color: #047857 !important;
            box-shadow: 0 4px 12px rgba(16, 185, 129, 0.18) !important;
        }
    }

    .stApp[data-theme="light"] div.aquamind-back-btn-wrapper div.stButton > button {
        background-color: #ffffff !important;
        border: 1px solid rgba(209, 213, 219, 0.8) !important;
        color: #0f172a !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04) !important;
    }

    .stApp[data-theme="light"] div.aquamind-back-btn-wrapper div.stButton > button:hover {
        background-color: #f0fdf4 !important;
        border-color: #10b981 !important;
        color: #047857 !important;
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.18) !important;
    }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def render_back_button(key_prefix: str = "nav") -> None:
    """
    Renders a contextual '← Back' button positioned at the top-left of the page.
    Automatically determines the previous workflow origin, returning the user
    to their previous page while preserving all session state and workflow data.

    Args:
        key_prefix: Unique key prefix for the Streamlit button widget.
    """
    inject_back_button_css()

    target_page = SessionStateManager.get_previous_page()
    target_title = PAGE_TITLE_MAP.get(target_page, "Dashboard")
    button_label = f"← Back to {target_title}"

    # Marker element to isolate and apply styling
    st.markdown("<div class='aquamind-back-btn-wrapper'>", unsafe_allow_html=True)
    if st.button(button_label, key=f"{key_prefix}_back_btn", help=f"Return to {target_title}"):
        SessionStateManager.navigate_back()
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
