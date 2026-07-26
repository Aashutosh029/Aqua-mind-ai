"""
Dashboard Page View for AquaMind AI.
Acts as the central Control Center and the single entry point for the analysis workflow.
"""
import streamlit as st
from app.components.layout.page_template import render_base_page
from app.state.session_state import session_state, SessionKeys

def render_page() -> None:
    """
    Renders the simplified analytics dashboard view.
    """
    user_info = session_state.current_user or {}
    user_name = user_info.get("full_name", "Farmer")
    
    # 1. Base layout structure
    render_base_page(
        title="AquaMind AI",
        breadcrumbs=["AquaMind AI", "Home"]
    )
    
    # 2. Control Center Overview Header
    st.markdown(
        f"<div class='custom-card mb-lg' style='text-align: center; padding: 40px 20px; border-top: 4px solid var(--primary-color);'>\n"
        f"  <span class='status-badge mb-md' style='background-color: rgba(var(--primary-rgb), 0.1); color: var(--primary-color); padding: 6px 12px; border-radius: 999px; font-size: 12px; font-weight: 600;'>Welcome, {user_name}</span>\n"
        f"  <h2 class='display-title mb-md' style='margin-top: 16px;'>AquaMind AI Control Center</h2>\n"
        f"  <p class='display-subtitle' style='max-width: 700px; margin: 0 auto; color: var(--text-secondary);'>\n"
        f"    An intelligent, AI-powered agricultural platform designed to synthesize weather patterns, groundwater telemetry, and geospatial data into actionable crop recommendations.\n"
        f"  </p>\n"
        f"</div>\n",
        unsafe_allow_html=True
    )
    
    st.markdown("<h3 class='section-title mb-md'>System Readiness</h3>", unsafe_allow_html=True)
    
    # 3. System Readiness Metrics
    status_cols = st.columns([1, 1, 1, 1])
    
    def render_status_metric(col, label, status_text, is_ready=True):
        color = "var(--primary-color)" if is_ready else "#f59e0b"
        icon = "🟢" if is_ready else "🟡"
        with col:
            st.markdown(
                f"<div class='custom-card' style='text-align: center; padding: 24px 16px; height: 100%;'>\n"
                f"  <div style='font-size: 20px; margin-bottom: 12px;'>{icon}</div>\n"
                f"  <div style='font-weight: 600; color: var(--text-primary); margin-bottom: 6px; font-size: 15px;'>{label}</div>\n"
                f"  <div style='font-size: 13px; color: {color}; font-weight: 500; letter-spacing: 0.5px; text-transform: uppercase;'>{status_text}</div>\n"
                f"</div>",
                unsafe_allow_html=True
            )
            
    render_status_metric(status_cols[0], "Weather API", "Operational", True)
    render_status_metric(status_cols[1], "Groundwater DB", "Connected", True)
    render_status_metric(status_cols[2], "Inference Engine", "Standby", True)
    render_status_metric(status_cols[3], "Geospatial Data", "Active", True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # 4. Unified Entry Point
    st.markdown("<h3 class='section-title mb-md'>Analysis Workflow</h3>", unsafe_allow_html=True)
    
    st.markdown(
        f"<div class='custom-card mb-md' style='padding: 30px; border-left: 4px solid var(--primary-color);'>\n"
        f"  <h4 style='color: var(--text-primary); margin-top: 0; margin-bottom: 12px;'>Standard Operational Procedure</h4>\n"
        f"  <p style='color: var(--text-secondary); margin-bottom: 0; font-size: 15px; line-height: 1.6;'>\n"
        f"    The analysis follows a strict, guided 5-step pipeline: <br><br>\n"
        f"    <strong>1. Weather Analytics</strong> → <strong>2. Groundwater Analytics</strong> → <strong>3. Map Context</strong> → <strong>4. Crop Recommendations</strong> → <strong>5. Reporting</strong>\n"
        f"  </p>\n"
        f"</div>",
        unsafe_allow_html=True
    )
    
    # The Start Analysis button is now exclusively located in the global footer.
