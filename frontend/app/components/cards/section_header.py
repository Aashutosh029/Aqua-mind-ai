"""
Section Header Component for AquaMind AI Frontend.
Provides consistent, modern visual headers with icon badges across workflow pages.
"""
import streamlit as st
import textwrap
from typing import Optional


def render_section_header(title: str, subtitle: Optional[str] = None, icon: str = "sparkles", color: str = "#38bdf8") -> None:
    """
    Renders a unified section header card.
    
    Args:
        title: Main header title.
        subtitle: Optional descriptive subtitle.
        icon: Lucide icon name.
        color: Accent color hex.
    """
    sub_html = f"<p style='margin: 4px 0 0 0; color: #94a3b8; font-size: 0.9rem;'>{subtitle}</p>" if subtitle else ""
    header_html = f"""<div style='margin-bottom: 20px;'>
<h3 style='margin: 0; color: {color}; font-size: 1.25rem; font-weight: 700; display: flex; align-items: center; gap: 8px;'>
<i class='lucide lucide-{icon}'></i> {title}
</h3>
{sub_html}
</div>"""
    st.markdown(textwrap.dedent(header_html).strip(), unsafe_allow_html=True)
