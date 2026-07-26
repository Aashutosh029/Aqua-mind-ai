"""
Page Header and Section Header UI Layout elements for AquaMind AI.
Provides unified headers and branding tags across views.
"""
import streamlit as st
from typing import Optional


def render_header(title: str, subtitle: Optional[str] = None) -> None:
    """
    Renders the page header block with a sleek logo-watermark style.
    
    Args:
        title: Main text title.
        subtitle: Supplementary text explaining the current page context.
    """
    st.markdown(f"<h1 style='margin-bottom: 0px;'>{title}</h1>", unsafe_allow_html=True)
    if subtitle:
        st.markdown(f"<p style='color: var(--text-secondary); font-size: 1.1rem; margin-top: 4px; margin-bottom: 24px;'>{subtitle}</p>", unsafe_allow_html=True)
    else:
        st.markdown("<div style='margin-bottom: 20px;'></div>", unsafe_allow_html=True)


def render_section_header(title: str, help_text: Optional[str] = None) -> None:
    """
    Renders a divider and section header for logical segment grouping.
    
    Args:
        title: Section title text.
        help_text: Optional information helper description.
    """
    st.markdown("---")
    if help_text:
        st.markdown(f"<h3 style='margin-bottom: 0px;'>{title}</h3>", unsafe_allow_html=True)
        st.markdown(f"<p style='color: var(--text-secondary); font-size: 0.9rem; margin-top: 2px; margin-bottom: 16px;'>{help_text}</p>", unsafe_allow_html=True)
    else:
        st.markdown(f"<h3 style='margin-bottom: 16px;'>{title}</h3>", unsafe_allow_html=True)
