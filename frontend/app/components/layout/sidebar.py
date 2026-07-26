"""
Workflow Navigator Component for AquaMind AI Frontend.
Provides a guided, step-by-step progress indicator and workflow navigation.
Aligns navigation dots to the left hand side of the bar as a pure progress tracker.
Aligns the 3-line hamburger menu (☰) flush against the far right hand side of the bar.
Applies identical glassmorphic dark container styling to both Guest and Authenticated navbars.
Guarantees perfect pixel-exact vertical center alignment for all Guest navbar buttons (Home, Sign In, Sign Up).
"""

from typing import Dict, List, Optional
import streamlit as st
from app.auth import auth_manager
from app.config.settings import settings
from app.state.session_state import SessionKeys, session_state

WORKFLOW_STEPS = [
    "dashboard",
    "weather_insights",
    "groundwater_analytics",
    "interactive_map",
    "crop_recommendation",
    "ai_explanation",
    "final_report",
]

WORKFLOW_TITLES = {
    "dashboard": "Dashboard",
    "weather_insights": "Weather Analytics",
    "groundwater_analytics": "Groundwater Analytics",
    "interactive_map": "Interactive Map",
    "crop_recommendation": "Crop Recommendation",
    "ai_explanation": "AI Explanation",
    "final_report": "Final Report",
}


def inject_global_styles():
    """
    Injects global CSS styles for left-aligned navbar progress dots, right-aligned 3-line menu button,
    and sleek glassmorphic container and button styling for both Guest and Authenticated navbars.
    """
    global_css = """
    <style>
    @keyframes slideDownFade {
        0% { transform: translateY(-20px); opacity: 0; }
        100% { transform: translateY(0); opacity: 1; }
    }
    
    /* Shared Glassmorphic Header Container Styling for Workflow and Guest Navbars */
    div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker),
    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) {
        background-color: rgba(255, 255, 255, 0.35) !important;
        backdrop-filter: blur(16px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(16px) saturate(180%) !important;
        border: 1px solid rgba(255, 255, 255, 0.4) !important;
        border-radius: 24px !important;
        padding: 10px 24px !important;
        margin-bottom: 24px !important;
        position: sticky !important;
        top: 10px !important;
        z-index: 999 !important;
        align-items: center !important;
        animation: slideDownFade 0.4s ease-out forwards;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08) !important;
    }

    @media (prefers-color-scheme: dark) {
        div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker),
        div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) {
            background-color: rgba(36, 49, 40, 0.65) !important;
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
        }
    }

    /* Workflow Column Alignment Rules */
    div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) > div[data-testid="column"]:nth-of-type(1) {
        display: flex !important;
        flex-direction: column !important;
        justify-content: center !important;
        align-items: flex-start !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) > div[data-testid="column"]:nth-of-type(2) {
        display: flex !important;
        flex-direction: row !important;
        justify-content: flex-end !important;
        align-items: center !important;
    }

    /* Guest Column Alignment Rules - Perfect Vertical Centering */
    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"] {
        display: flex !important;
        flex-direction: row !important;
        align-items: center !important;
        justify-content: flex-start !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(3),
    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(4) {
        justify-content: flex-end !important;
    }

    /* Modern Guest Navbar Button Styling Overrides */
    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) div.stButton {
        margin: 0 !important;
        padding: 0 !important;
        width: auto !important;
        display: flex !important;
        align-items: center !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) div.stButton > button {
        border-radius: 9999px !important;
        border: 1px solid rgba(255, 255, 255, 0.15) !important;
        background-color: rgba(255, 255, 255, 0.06) !important;
        color: #f8fafc !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        padding: 6px 16px !important;
        height: 38px !important;
        min-height: 38px !important;
        max-height: 38px !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        transition: all 0.2s ease-in-out !important;
        box-shadow: none !important;
        margin: 0 !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) div.stButton > button:hover {
        background-color: rgba(16, 185, 129, 0.2) !important;
        border-color: #10b981 !important;
        color: #34d399 !important;
        transform: translateY(-1px) !important;
    }

    /* Primary Filled Accent for Sign Up Button */
    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(4) div.stButton > button {
        background-color: #059669 !important;
        border: 1px solid #10b981 !important;
        color: #ffffff !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(4) div.stButton > button:hover {
        background-color: #10b981 !important;
        color: #ffffff !important;
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3) !important;
    }

    .workflow-dots-container {
        text-align: left;
        margin-bottom: 0px;
        padding-left: 2px;
        display: flex;
        align-items: center;
    }
    
    .workflow-dot {
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        margin-right: 8px;
        background-color: transparent;
        border: 2px solid var(--primary-color);
        transition: all 0.3s ease;
    }
    
    .workflow-dot.completed {
        background-color: var(--primary-color);
    }
    
    .workflow-dot.current {
        background-color: var(--primary-color);
        transform: scale(1.3);
        box-shadow: 0 0 8px rgba(var(--primary-rgb), 0.5);
    }

    /* 3-Line Menu Container & Icon Button Styling */
    div[data-testid="stPopover"] {
        margin-left: auto !important;
        display: flex !important;
        justify-content: flex-end !important;
        width: fit-content !important;
    }

    div[data-testid="stPopover"] > button {
        height: 40px !important;
        min-height: 40px !important;
        width: 42px !important;
        min-width: 42px !important;
        max-width: 42px !important;
        background-color: var(--card-bg) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 10px !important;
        padding: 0 !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        float: right !important;
        margin-left: auto !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08) !important;
        transition: all 0.2s ease-in-out !important;
    }
    div[data-testid="stPopover"] > button:hover {
        border-color: var(--primary-color) !important;
        transform: scale(1.05);
    }
    div[data-testid="stPopover"] > button p {
        color: var(--primary-color) !important;
        font-size: 22px !important;
        font-weight: 700 !important;
        line-height: 1 !important;
        margin: 0 !important;
    }
    </style>
    """
    st.markdown(global_css, unsafe_allow_html=True)


def render_profile_section():
    """
    Renders the Profile Section dropdown menu using a 3-line hamburger icon (☰).
    Provides access to Profile, Settings, and Logout aligned flush to the right.
    """
    # 3-Line Hamburger Menu Icon Label
    with st.popover("☰", help="Account & Settings Menu"):
        if st.button(
            "👤 Profile", key="menu_profile_btn", use_container_width=True
        ):
            session_state.set(SessionKeys.SELECTED_PAGE, "profile")
            st.rerun()

        if st.button(
            "⚙️ Settings", key="menu_settings_btn", use_container_width=True
        ):
            session_state.set(SessionKeys.SELECTED_PAGE, "settings")
            st.rerun()

        if st.button(
            "🚪 Logout", key="menu_logout_btn", use_container_width=True
        ):
            try:
                auth_manager.logout()
            except Exception as e:
                st.error(f"Logout failed: {str(e)}")
            st.rerun()


def render_sidebar() -> str:
    """
    Renders the Workflow Navigator.
    """
    inject_global_styles()
    current_page = session_state.get(SessionKeys.SELECTED_PAGE, "landing")

    if session_state.is_authenticated:
        if current_page not in WORKFLOW_STEPS:
            if current_page not in [
                "profile",
                "settings",
                "user_management",
                "reports",
            ]:
                current_page = "dashboard"
                session_state.set(SessionKeys.SELECTED_PAGE, current_page)

        current_idx = (
            WORKFLOW_STEPS.index(current_page)
            if current_page in WORKFLOW_STEPS
            else -1
        )

        nav_cols = st.columns([7, 1], vertical_alignment="center")

        with nav_cols[0]:
            st.markdown(
                "<div class='workflow-nav-marker'></div>",
                unsafe_allow_html=True,
            )
            if current_idx >= 0:
                dots_html = ""
                for i in range(len(WORKFLOW_STEPS)):
                    if i < current_idx:
                        dots_html += (
                            "<div class='workflow-dot completed'></div>"
                        )
                    elif i == current_idx:
                        dots_html += "<div class='workflow-dot current'></div>"
                    else:
                        dots_html += "<div class='workflow-dot'></div>"

                # Render purely the progress dots indicator (no text title beneath)
                st.markdown(
                    f"<div class='workflow-dots-container'>{dots_html}</div>",
                    unsafe_allow_html=True,
                )

        with nav_cols[1]:
            render_profile_section()

    else:
        if current_page not in ["landing", "login", "register"]:
            current_page = "landing"
            session_state.set(SessionKeys.SELECTED_PAGE, current_page)

        # Marker element placed before columns to trigger container CSS without injecting height inside column 1
        st.markdown(
            "<div class='guest-nav-marker' style='display:none;'></div>",
            unsafe_allow_html=True,
        )

        nav_cols = st.columns([2, 5, 1.5, 1.5], vertical_alignment="center")
        with nav_cols[0]:
            if st.button("🏠 Home", key="guest_nav_landing"):
                session_state.set(SessionKeys.SELECTED_PAGE, "landing")
                st.rerun()
        with nav_cols[1]:
            st.empty()
        with nav_cols[2]:
            if st.button("🔐 Sign In", key="guest_nav_login"):
                session_state.set(SessionKeys.SELECTED_PAGE, "login")
                st.rerun()
        with nav_cols[3]:
            if st.button("📝 Sign Up", key="guest_nav_register"):
                session_state.set(SessionKeys.SELECTED_PAGE, "register")
                st.rerun()

    return current_page
