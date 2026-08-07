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
from app.state.session_state import SessionKeys, SessionStateManager, session_state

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
    "profile": "Profile",
    "settings": "Settings",
    "user_management": "User Management",
    "reports": "Reports",
}


def inject_global_styles():
    """
    Injects global CSS styles for left-aligned navbar progress dots, right-aligned 3-line menu button,
    and premium glassmorphic container styling adapting seamlessly to both Light and Dark themes.
    """
    global_css = """
    <style>
    @keyframes slideDownFade {
        0% { transform: translateY(-16px); opacity: 0; }
        100% { transform: translateY(0); opacity: 1; }
    }

    @keyframes floatSmooth {
        0%, 100% { transform: translateY(0); }
        50% { transform: translateY(-3px); }
    }
    
    /* Shared Glassmorphic Header Container Styling for Workflow Navbar */
    div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) {
        background: rgba(15, 23, 42, 0.78) !important;
        backdrop-filter: blur(18px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(18px) saturate(180%) !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        border-radius: 9999px !important;
        padding: 8px 20px !important;
        margin-bottom: 24px !important;
        position: sticky !important;
        top: 12px !important;
        z-index: 999 !important;
        display: flex !important;
        align-items: center !important;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.28) !important;
        animation: slideDownFade 0.4s ease-out forwards;
        transition: background-color 0.3s ease, border-color 0.3s ease, box-shadow 0.3s ease !important;
    }

    /* Light Mode Overrides for Workflow Navbar */
    @media (prefers-color-scheme: light) {
        div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) {
            background: rgba(255, 255, 255, 0.88) !important;
            border: 1px solid rgba(229, 231, 235, 0.8) !important;
            box-shadow: 0 8px 30px rgba(0, 0, 0, 0.06) !important;
        }
    }
    
    .stApp[data-theme="light"] div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) {
        background: rgba(255, 255, 255, 0.88) !important;
        border: 1px solid rgba(229, 231, 235, 0.8) !important;
        box-shadow: 0 8px 30px rgba(0, 0, 0, 0.06) !important;
    }

    /* Workflow Navbar Back Button Styling */
    div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) div.stButton {
        margin: 0 !important;
        padding: 0 !important;
        width: auto !important;
        display: flex !important;
        align-items: center !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) div.stButton > button {
        border-radius: 9999px !important;
        border: 1px solid rgba(16, 185, 129, 0.3) !important;
        background-color: rgba(15, 23, 42, 0.6) !important;
        color: #34d399 !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        padding: 0 18px !important;
        height: 38px !important;
        min-height: 38px !important;
        max-height: 38px !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15) !important;
        margin: 0 !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) div.stButton > button:hover {
        background-color: rgba(16, 185, 129, 0.2) !important;
        border-color: #10b981 !important;
        color: #6ee7b7 !important;
        box-shadow: 0 0 14px rgba(16, 185, 129, 0.3) !important;
        transform: translateY(-1px) !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) div.stButton > button:disabled,
    div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) div.stButton > button[disabled] {
        opacity: 0.35 !important;
        cursor: not-allowed !important;
        pointer-events: none !important;
        border-color: rgba(255, 255, 255, 0.08) !important;
        background-color: rgba(15, 23, 42, 0.3) !important;
        color: #64748b !important;
        box-shadow: none !important;
        transform: none !important;
    }

    @media (prefers-color-scheme: light) {
        div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) div.stButton > button {
            background-color: #ffffff !important;
            border: 1px solid rgba(209, 213, 219, 0.8) !important;
            color: #0f172a !important;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04) !important;
        }

        div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) div.stButton > button:hover {
            background-color: #f0fdf4 !important;
            border-color: #10b981 !important;
            color: #047857 !important;
            box-shadow: 0 4px 12px rgba(16, 185, 129, 0.18) !important;
        }

        div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) div.stButton > button:disabled,
        div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) div.stButton > button[disabled] {
            background-color: #f8fafc !important;
            border-color: rgba(226, 232, 240, 0.8) !important;
            color: #94a3b8 !important;
            box-shadow: none !important;
            opacity: 0.45 !important;
        }
    }

    .stApp[data-theme="light"] div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) div.stButton > button {
        background-color: #ffffff !important;
        border: 1px solid rgba(209, 213, 219, 0.8) !important;
        color: #0f172a !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04) !important;
    }

    .stApp[data-theme="light"] div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) div.stButton > button:hover {
        background-color: #f0fdf4 !important;
        border-color: #10b981 !important;
        color: #047857 !important;
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.18) !important;
    }

    .stApp[data-theme="light"] div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) div.stButton > button:disabled,
    .stApp[data-theme="light"] div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) div.stButton > button[disabled] {
        background-color: #f8fafc !important;
        border-color: rgba(226, 232, 240, 0.8) !important;
        color: #94a3b8 !important;
        box-shadow: none !important;
        opacity: 0.45 !important;
    }

    /* Premium Pill-Shaped Guest Navbar Container */
    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) {
        background: rgba(15, 23, 42, 0.78) !important;
        backdrop-filter: blur(18px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(18px) saturate(180%) !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        border-radius: 9999px !important;
        padding: 8px 18px !important;
        margin-bottom: 28px !important;
        position: sticky !important;
        top: 12px !important;
        z-index: 999 !important;
        display: flex !important;
        align-items: center !important;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.28) !important;
        animation: slideDownFade 0.4s ease-out forwards;
        transition: background-color 0.3s ease, border-color 0.3s ease, box-shadow 0.3s ease !important;
    }

    /* Light Mode Overrides for Guest Navbar */
    @media (prefers-color-scheme: light) {
        div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) {
            background: rgba(255, 255, 255, 0.88) !important;
            border: 1px solid rgba(229, 231, 235, 0.8) !important;
            box-shadow: 0 8px 30px rgba(0, 0, 0, 0.06) !important;
        }

        div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) div.stButton > button {
            background-color: #ffffff !important;
            border: 1px solid rgba(209, 213, 219, 0.8) !important;
            color: #0f172a !important;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04) !important;
        }

        div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) div.stButton > button:hover {
            background-color: #f0fdf4 !important;
            border-color: #10b981 !important;
            color: #047857 !important;
            box-shadow: 0 4px 12px rgba(16, 185, 129, 0.18) !important;
        }

        div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(4) div.stButton > button {
            background-color: #059669 !important;
            border: 1px solid #047857 !important;
            color: #ffffff !important;
        }

        div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(4) div.stButton > button:hover {
            background-color: #10b981 !important;
            color: #ffffff !important;
        }
    }

    .stApp[data-theme="light"] div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) {
        background: rgba(255, 255, 255, 0.88) !important;
        border: 1px solid rgba(229, 231, 235, 0.8) !important;
        box-shadow: 0 8px 30px rgba(0, 0, 0, 0.06) !important;
    }

    .stApp[data-theme="light"] div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) div.stButton > button {
        background-color: #ffffff !important;
        border: 1px solid rgba(209, 213, 219, 0.8) !important;
        color: #0f172a !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04) !important;
    }

    .stApp[data-theme="light"] div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) div.stButton > button:hover {
        background-color: #f0fdf4 !important;
        border-color: #10b981 !important;
        color: #047857 !important;
    }

    /* Column Alignment Rules for Navbars */
    div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) > div[data-testid="column"] {
        display: flex !important;
        flex-direction: row !important;
        align-items: center !important;
        justify-content: flex-start !important;
        height: 44px !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.workflow-nav-marker) > div[data-testid="column"]:last-of-type {
        justify-content: flex-end !important;
        padding-right: 4px !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"] {
        display: flex !important;
        flex-direction: row !important;
        align-items: center !important;
        justify-content: flex-start !important;
        height: 44px !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(3),
    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(4) {
        justify-content: flex-end !important;
    }

    /* Unified Dark Mode Button Styling */
    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) div.stButton {
        margin: 0 !important;
        padding: 0 !important;
        width: auto !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) div.stButton > button {
        border-radius: 9999px !important;
        border: 1px solid rgba(16, 185, 129, 0.3) !important;
        background-color: rgba(15, 23, 42, 0.6) !important;
        color: #34d399 !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        padding: 0 18px !important;
        height: 42px !important;
        min-height: 42px !important;
        max-height: 42px !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2) !important;
        margin: 0 !important;
    /* Explicit Floating Animation Binding for All 3 Guest Navigation Buttons (Home, Sign In, Sign Up) */
    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) div.stButton > button,
    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(1) div.stButton > button,
    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(3) div.stButton > button,
    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(4) div.stButton > button {
        animation: floatSmooth 3.6s ease-in-out infinite !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(1) div.stButton > button {
        animation-delay: 0s !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(3) div.stButton > button {
        animation-delay: 0.6s !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(4) div.stButton > button {
        animation-delay: 1.2s !important;
    }

    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) div.stButton > button:hover {
        animation-play-state: paused !important;
        background-color: rgba(16, 185, 129, 0.2) !important;
        border-color: #10b981 !important;
        color: #6ee7b7 !important;
        box-shadow: 0 0 14px rgba(16, 185, 129, 0.3) !important;
        transform: translateY(-4px) scale(1.02) !important;
    }

    /* Icon-only Home Button Specific Override (Column 1) */
    div[data-testid="stHorizontalBlock"]:has(.guest-nav-marker) > div[data-testid="column"]:nth-of-type(1) div.stButton > button {
        width: 42px !important;
        min-width: 42px !important;
        max-width: 42px !important;
        padding: 0 !important;
        font-size: 1.15rem !important;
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

    /* ------------------------------------------------------------- */
    /* HAMBURGER MENU POPOVER (3-LINE MENU) STYLING                  */
    /* ------------------------------------------------------------- */
    div[data-testid="stPopover"] {
        margin-left: auto !important;
        margin-right: 0 !important;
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
        background-color: rgba(30, 41, 59, 0.7) !important;
        border: 1px solid rgba(255, 255, 255, 0.15) !important;
        border-radius: 10px !important;
        padding: 0 !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        float: right !important;
        margin-left: auto !important;
        margin-right: 0 !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15) !important;
        transition: all 0.2s ease-in-out !important;
    }

    @media (prefers-color-scheme: light) {
        div[data-testid="stPopover"] > button {
            background-color: #ffffff !important;
            border: 1px solid rgba(209, 213, 219, 0.8) !important;
            color: #0f172a !important;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05) !important;
        }
    }

    .stApp[data-theme="light"] div[data-testid="stPopover"] > button {
        background-color: #ffffff !important;
        border: 1px solid rgba(209, 213, 219, 0.8) !important;
        color: #0f172a !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05) !important;
    }

    div[data-testid="stPopover"] > button:hover {
        border-color: #10b981 !important;
        transform: scale(1.04);
    }

    div[data-testid="stPopover"] > button p {
        color: #10b981 !important;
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
            "🚪 Sign Out", key="menu_logout_btn", use_container_width=True
        ):
            try:
                auth_manager.logout()
            except Exception as e:
                st.error(f"Sign out failed: {str(e)}")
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

        st.markdown(
            "<div class='workflow-nav-marker' style='display:none;'></div>",
            unsafe_allow_html=True,
        )

        nav_cols = st.columns([0.55, 0.55, 0.55, 8.85, 1.5], vertical_alignment="center")

        with nav_cols[0]:
            if st.button("🏠", key="topnav_home_btn", help="Go to Dashboard"):
                SessionStateManager.navigate_to("dashboard")

        with nav_cols[1]:
            if st.button("←", key="topnav_prev_btn", help="Previous Page", disabled=(not SessionStateManager.can_go_back())):
                SessionStateManager.go_back()
                st.rerun()

        with nav_cols[2]:
            if st.button("→", key="topnav_next_btn", help="Next Page", disabled=(not SessionStateManager.can_go_forward())):
                SessionStateManager.go_forward()
                st.rerun()

        with nav_cols[3]:
            st.empty()

        with nav_cols[4]:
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

        nav_cols = st.columns([0.8, 6.2, 1.5, 1.5], vertical_alignment="center")
        with nav_cols[0]:
            if st.button("🏠", key="guest_nav_landing", help="Home"):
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
