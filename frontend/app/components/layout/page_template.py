"""
Base Page Template Utility for AquaMind AI.
Standardizes page layout, renders titles, subtitles, breadcrumbs, and layout containers.
"""
import streamlit as st
from typing import List, Optional
from app.components.layout.header import render_header
from app.components.layout.footer import render_footer


def render_base_page(
    title: str,
    subtitle: Optional[str] = None,
    breadcrumbs: Optional[List[str]] = None
) -> None:
    """
    Renders the unified base layout template for pages.
    Includes breadcrumbs navigation indicators and page header banners.
    
    Args:
        title: Main text heading.
        subtitle: Helper subheading.
        breadcrumbs: List of step elements (e.g. ['Home', 'Analytics']).
    """
    # 1. Render Breadcrumbs Placeholder
    if breadcrumbs:
        crumb_text = " / ".join(crumb for crumb in breadcrumbs)
        st.markdown(
            f"<div style='font-size: 0.85rem; margin-bottom: 12px; color: var(--text-secondary); font-family: var(--font-sans); font-weight: 500; letter-spacing: 0.5px;'>"
            f"📍 {crumb_text.upper()}"
            f"</div>",
            unsafe_allow_html=True
        )

    # 2. Render Page Title Banner
    render_header(title, subtitle)
