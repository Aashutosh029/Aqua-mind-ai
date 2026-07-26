"""
Information Card Container Component for AquaMind AI.
Provides reusable styled layout wrappers around text content blocks.
"""
import streamlit as st
from typing import Optional


def render_info_card(
    title: str,
    content: str,
    icon: Optional[str] = None
) -> None:
    """
    Renders a custom information panel container.
    
    Args:
        title: Header text for the card.
        content: Main text content (HTML/markdown supported).
        icon: Optional visual indicator icon character (e.g. '💡').
    """
    if icon:
        if icon.isalnum() and len(icon) > 1:
            icon_prefix = f"<i class='lucide lucide-{icon}' style='font-size: 1.15rem; margin-right: 8px; vertical-align: middle;'></i> "
        else:
            icon_prefix = f"<span style='font-size: 1.25rem; margin-right: 8px;'>{icon}</span>"
    else:
        icon_prefix = ""
    
    card_html = f"""
    <div class="custom-card">
        <h4 style="margin-top: 0px; margin-bottom: 12px; display: flex; align-items: center;">
            {icon_prefix}{title}
        </h4>
        <div style="font-size: 0.95rem; color: var(--text-secondary); line-height: 1.5;">
            {content}
        </div>
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)
