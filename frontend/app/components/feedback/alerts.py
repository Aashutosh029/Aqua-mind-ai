"""
Alerts and User Status Notification Components for AquaMind AI.
Provides unified, premium status banners for warnings, errors, and success updates.
"""
import streamlit as st
from typing import Dict


def _render_alert_banner(message: str, severity: str) -> None:
    """Helper method rendering custom alert blocks using HTML and Lucide icons."""
    alert_themes: Dict[str, Dict[str, str]] = {
        "success": {
            "bg": "rgba(var(--secondary-rgb), 0.1)",
            "border": "var(--secondary-color)",
            "color": "var(--accent-color)",
            "icon": "check-circle"
        },
        "warning": {
            "bg": "rgba(var(--border-rgb), 0.15)",
            "border": "var(--border-color)",
            "color": "var(--text-secondary)",
            "icon": "alert-triangle"
        },
        "danger": {
            "bg": "rgba(var(--primary-rgb), 0.1)",
            "border": "var(--primary-color)",
            "color": "var(--primary-color)",
            "icon": "x-circle"
        }
    }
    
    theme = alert_themes.get(severity, alert_themes["warning"])
    
    alert_html = f"""
    <div style="
        background-color: {theme['bg']};
        border-left: 5px solid {theme['border']};
        color: {theme['color']};
        padding: 16px;
        border-radius: var(--radius-sm);
        margin-bottom: 20px;
        display: flex;
        align-items: center;
        gap: 12px;
        box-shadow: var(--box-shadow-sm);
    ">
        <span style="font-size: 1.25rem; display: flex; align-items: center; justify-content: center;">
            <i class="lucide lucide-{theme['icon']}" style="color: {theme['border']};"></i>
        </span>
        <span style="font-weight: 600; font-size: 0.95rem; font-family: var(--font-sans);">{message}</span>
    </div>
    """
    st.markdown(alert_html, unsafe_allow_html=True)


def render_success_alert(message: str) -> None:
    """Renders a success notification banner."""
    _render_alert_banner(message, "success")


def render_warning_alert(message: str) -> None:
    """Renders a warning alert banner."""
    _render_alert_banner(message, "warning")


def render_error_alert(message: str) -> None:
    """Renders an error alert banner."""
    _render_alert_banner(message, "danger")


def render_recommendation_generated_success() -> None:
    """Renders success alert when a new recommendation is calculated."""
    render_success_alert("Crop suitability recommendation generated successfully by the ML Core engine.")


def render_report_exported_success() -> None:
    """Renders success alert when a report is downloaded."""
    render_success_alert("PDF Security Audit report exported and downloaded successfully.")


def render_settings_saved_success() -> None:
    """Renders success alert when preferences are updated."""
    render_success_alert("Platform profile preferences updated and saved successfully.")


def render_auth_success() -> None:
    """Renders success alert upon successful login."""
    render_success_alert("Identity authenticated successfully. Welcome back to AquaMind AI.")
