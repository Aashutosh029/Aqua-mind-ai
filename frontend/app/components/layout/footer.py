"""
Page Footer UI Layout component for AquaMind AI.
Renders branding details, version parameters, and bottom Previous/Next storytelling navigation.
"""
import streamlit as st
from app.config.settings import settings
from app.state.session_state import session_state, SessionKeys


def render_footer() -> None:
    """
    Renders the platform footer at the bottom of the active page layout.
    Includes Previous / Next page storytelling controls.
    """
    # 1. Active storytelling controls (if authenticated)
    if session_state.is_authenticated:
        current_page = session_state.get(SessionKeys.SELECTED_PAGE)
        routes = [
            "dashboard", 
            "weather_insights", 
            "groundwater_analytics", 
            "interactive_map",
            "crop_recommendation", 
            "reports"
        ]
        
        if current_page in routes:
            idx = routes.index(current_page)
            
            st.markdown("<br><br><hr style='border-top: 1px solid var(--border-color); margin-bottom: 20px;'><br>", unsafe_allow_html=True)
            nav_cols = st.columns([1, 4, 1])
            
            # DASHBOARD (Start Analysis only)
            if idx == 0:
                with nav_cols[1]:
                    if st.button("Start Analysis →", key="footer_start_btn", type="primary", use_container_width=True):
                        session_state.set(SessionKeys.SELECTED_PAGE, routes[1])
                        st.rerun()
                        
            # INTERMEDIATE PAGES
            elif 0 < idx < len(routes) - 1:
                with nav_cols[0]:
                    if st.button("← Previous", key="footer_prev_btn", use_container_width=True):
                        session_state.set(SessionKeys.SELECTED_PAGE, routes[idx - 1])
                        st.rerun()
                with nav_cols[2]:
                    if st.button("Next →", key="footer_next_btn", type="primary", use_container_width=True):
                        session_state.set(SessionKeys.SELECTED_PAGE, routes[idx + 1])
                        st.rerun()
                        
            # FINAL PAGE (Reports)
            elif idx == len(routes) - 1:
                with nav_cols[0]:
                    if st.button("← Previous", key="footer_prev_btn", use_container_width=True):
                        session_state.set(SessionKeys.SELECTED_PAGE, routes[idx - 1])
                        st.rerun()
                with nav_cols[2]:
                    if st.button("Finish Analysis ✓", key="footer_finish_btn", type="primary", use_container_width=True):
                        session_state.set(SessionKeys.SELECTED_PAGE, "dashboard")
                        st.rerun()

    # 2. Main Footer Content
    st.markdown("<br><br><br>", unsafe_allow_html=True)
    st.markdown("<hr style='border-top: 1px solid var(--border-color); margin-bottom: 20px;'>", unsafe_allow_html=True)
    
    footer_cols = st.columns([2, 1, 1])
    
    with footer_cols[0]:
        st.markdown(
            f"**{settings.PROJECT_NAME}** - AI-Powered Water Intelligence  \n"
            f"Empowering sustainable agriculture and smart groundwater decision support."
        )
        
    with footer_cols[1]:
        st.markdown(
            "**Platform Links**  \n"
            "- [Documentation](https://github.com/Aashutosh029/Aqua-mind-ai)  \n"
            "- [GCP Architecture](https://cloud.google.com)"
        )
        
    with footer_cols[2]:
        st.markdown(
            f"**Metadata**  \n"
            f"Version: `{settings.VERSION}`  \n"
            f"Author: {settings.AUTHOR}"
        )
        
    st.markdown(
        "<div style='text-align: center; font-size: 0.8rem; color: var(--text-secondary); margin-top: 20px; font-family: var(--font-sans);'>"
        "© 2026 AquaMind AI. All rights reserved. Made for sustainable farming."
        "</div>",
        unsafe_allow_html=True
    )
