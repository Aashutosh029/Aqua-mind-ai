"""
AquaMind AI Frontend Main Application Entrypoint.
Responsible for bootstrapping configurations, logging, state management, CSS injections, and page dispatching.
"""
import os
import sys
# Resolve and append the frontend directory to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from app.config.settings import settings as app_settings
from app.utils.logger import get_logger
from app.state.session_state import SessionKeys, SessionStateManager, session_state
from app.styles.theme import inject_custom_css
from app.components.layout.sidebar import render_sidebar
from app.components.layout.footer import render_footer
from app.components.feedback.errors import render_error_state
from app.auth import auth_manager
from app.auth.auth_guard import guard_authenticated_page, guard_guest_page
from app.pages import (
    landing, login, register, home, dashboard, crop_recommendation, ai_explanation, final_report,
    weather_insights, groundwater_analytics, interactive_map, reports, user_management, settings
)

# Instantiate entrypoint logger
logger = get_logger("aquamind.main")


def bootstrap_app() -> None:
    """
    Sets up page properties and session states.
    Must be called before rendering any widgets.
    """
    # 1. Establish Streamlit configurations
    st.set_page_config(
        page_title=app_settings.PAGE_TITLE,
        page_icon=app_settings.PAGE_ICON,
        layout=app_settings.LAYOUT,
        initial_sidebar_state="collapsed"
    )

    # 2. Inject CSS customization properties and classes immediately to prevent FOUC
    inject_custom_css()

    # 3. Setup Session State Schema
    session_state.initialize()

    # 4. Synchronize / restore active session on start
    auth_manager.check_auth_session()


def main() -> None:
    """
    Main application loop.
    """
    try:
        # Bootstrap setup
        bootstrap_app()

        # Render sidebar workflow navigator
        selected_route = render_sidebar()
        
        logger.debug(f"Navigating to route: '{selected_route}'")

        # Track navigation history
        if selected_route not in ("profile", "settings", "user_management", "login", "register", "landing"):
            SessionStateManager.set_previous_page(selected_route)
        SessionStateManager.push_page(selected_route)

        # Centralized Page Guards Enforcement
        if selected_route in ("login", "register"):
            guard_guest_page()
        elif selected_route != "landing":
            guard_authenticated_page()

        # Routing map
        page_dispatch = {
            "landing": landing.render_page,
            "login": login.render_page,
            "register": register.render_page,
            "home": home.render_page,
            "dashboard": dashboard.render_page,
            "weather_insights": weather_insights.render_page,
            "groundwater_analytics": groundwater_analytics.render_page,
            "interactive_map": interactive_map.render_page,
            "crop_recommendation": crop_recommendation.render_page,
            "ai_explanation": ai_explanation.render_page,
            "final_report": final_report.render_page,
            "reports": reports.render_page,
            "profile": user_management.render_page,
            "user_management": user_management.render_page,
            "settings": settings.render_page
        }

        # Dispatch view
        render_view = page_dispatch.get(selected_route, login.render_page)
        
        # Globally reset scroll position to top (0, 0) for all page transitions
        from app.utils.scroll import reset_scroll_position
        reset_scroll_position()

        # Execute the page view
        if callable(render_view):
            render_view()

        # Render standard footer
        render_footer()

    except Exception as e:
        logger.exception("A fatal error occurred during page rendering.")
        
        if app_settings.DEBUG_MODE:
            st.error(f"Development Exception: {str(e)}")
            st.exception(e)
        else:
            render_error_state(
                error=e,
                title="Application Error",
                user_message="AquaMind AI encountered a problem rendering this page. Please refresh or try again."
            )


if __name__ == "__main__":
    main()
