"""
Status Badge Component for AquaMind AI Frontend.
Provides visual badges with semantic color definitions.
"""
import streamlit as st
from typing import Dict


def render_status_badge(text: str, severity: str = "info") -> None:
    """
    Renders an inline status badge with appropriate semantic styling.
    
    Args:
        text: Status label.
        severity: Semantic level ('success', 'warning', 'danger', 'info').
    """
    badge_colors: Dict[str, Dict[str, str]] = {
        "success": {"bg": "rgba(var(--secondary-rgb), 0.15)", "color": "var(--secondary-color)"},
        "warning": {"bg": "rgba(var(--border-rgb), 0.25)", "color": "var(--text-secondary)"},
        "danger": {"bg": "rgba(var(--primary-rgb), 0.15)", "color": "var(--primary-color)"},
        "info": {"bg": "rgba(var(--accent-rgb), 0.15)", "color": "var(--accent-color)"}
    }
    
    colors = badge_colors.get(severity.lower(), badge_colors["info"])
    
    st.markdown(
        f"<span style='background-color: {colors['bg']}; "
        f"color: {colors['color']}; "
        f"padding: 6px 12px; "
        f"border-radius: 9999px; "
        f"font-size: 0.8rem; "
        f"font-weight: 700; "
        f"font-family: var(--font-mono); "
        f"letter-spacing: 0.5px; "
        f"display: inline-block; "
        f"text-transform: uppercase;'>"
        f"{text}"
        f"</span>",
        unsafe_allow_html=True
    )
