"""
Environmental Alert Card Component for AquaMind AI Frontend.
Renders structured environmental alerts and hazard warnings with severity badges.
"""
import streamlit as st
import textwrap
from typing import Dict, Any, List


def get_alert_severity_props(severity: str) -> Dict[str, str]:
    """Returns color, bg, and icon for alert severity levels."""
    sev_lower = severity.lower()
    if sev_lower in ("critical", "high"):
        return {"color": "#ef4444", "bg": "rgba(239, 68, 68, 0.15)", "border": "rgba(239, 68, 68, 0.3)", "icon": "alert-triangle"}
    elif sev_lower == "medium":
        return {"color": "#f59e0b", "bg": "rgba(245, 158, 11, 0.15)", "border": "rgba(245, 158, 11, 0.3)", "icon": "alert-circle"}
    else:
        return {"color": "#38bdf8", "bg": "rgba(14, 165, 233, 0.15)", "border": "rgba(14, 165, 233, 0.3)", "icon": "info"}


def render_alert_card(alert_data: Dict[str, Any]) -> None:
    """
    Renders visual card for a single EnvironmentalAlert dictionary.
    """
    alert_type = str(alert_data.get("alert_type", "Warning"))
    severity = str(alert_data.get("severity", "Medium"))
    message = str(alert_data.get("message", ""))
    
    props = get_alert_severity_props(severity)
    
    raw_html = f"""<div style="background: {props['bg']}; border: 1px solid {props['border']}; border-left: 5px solid {props['color']}; padding: 14px 18px; border-radius: 8px; margin-bottom: 12px;">
<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
<strong style="color: {props['color']}; font-size: 0.95rem; display: flex; align-items: center; gap: 6px;">
<i class="lucide lucide-{props['icon']}"></i> {alert_type}
</strong>
<span style="background: {props['color']}; color: #ffffff; font-size: 0.75rem; font-weight: 700; padding: 2px 8px; border-radius: 9999px; text-transform: uppercase;">
{severity}
</span>
</div>
<p style="margin: 0; color: #f8fafc; font-size: 0.88rem; line-height: 1.5;">
{message}
</p>
</div>"""

    st.markdown(textwrap.dedent(raw_html).strip(), unsafe_allow_html=True)


def render_alerts_section(alerts: List[Dict[str, Any]]) -> None:
    """
    Renders list of alert cards or a success badge if no active alerts exist.
    """
    if not alerts:
        raw_success_html = """<div style="background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.25); border-left: 4px solid #10b981; padding: 12px 16px; border-radius: 8px; margin-bottom: 20px;">
<span style="color: #34d399; font-weight: 600; font-size: 0.9rem; display: flex; align-items: center; gap: 8px;">
<i class="lucide lucide-check-circle"></i> No acute environmental risks or climate hazards reported for this district.
</span>
</div>"""
        st.markdown(textwrap.dedent(raw_success_html).strip(), unsafe_allow_html=True)
        return

    for alert in alerts:
        render_alert_card(alert)
