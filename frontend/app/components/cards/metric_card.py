"""
Metric Card Component for AquaMind AI.
Renders sleek, custom visual metric panels with comparisons.
"""
import streamlit as st
from typing import Optional, Union


def render_metric_card(
    title: str,
    value: Union[str, float, int],
    delta: Optional[str] = None,
    delta_severity: str = "success",
    help_text: Optional[str] = None,
    icon_class: Optional[str] = None,
    return_html: bool = False
) -> Optional[str]:
    """
    Renders a unified metric block with comparisons and tooltips.
    """
    tooltip_html = ""
    if help_text:
        tooltip_html = f"<span title='{help_text}' style='cursor: help; font-size: 0.85rem; color: var(--text-secondary); margin-left: 6px;'>ℹ️</span>"
        
    delta_class = "delta-up" if delta_severity == "success" else "delta-down"
    
    delta_html = ""
    if delta:
        delta_html = f"<div class='custom-metric-delta {delta_class}'>{delta}</div>"
        
    icon_html = ""
    if icon_class:
        icon_html = f"<i class='lucide {icon_class}' style='color: var(--primary-color); font-size: 1.1rem; margin-right: 6px;'></i>"
        
    card_html = f"""
    <div class="custom-metric-card" style="height: 100%; padding: 20px; display: flex; flex-direction: column; justify-content: flex-start; gap: 8px;">
        <div class="custom-metric-title" style="display: flex; align-items: center; margin-bottom: 0; font-size: 0.8rem; color: var(--text-secondary);">
            {icon_html}{title} {tooltip_html}
        </div>
        <div class="custom-metric-value" style="font-size: 1.6rem; font-weight: 700; color: var(--text-primary); margin-top: 4px;">
            {value}
        </div>
        {delta_html}
    </div>
    """
    
    if return_html:
        return card_html
    st.markdown(card_html.replace('\n', ''), unsafe_allow_html=True)
    return None
