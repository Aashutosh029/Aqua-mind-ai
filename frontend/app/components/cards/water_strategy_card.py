"""
Water Strategy Card Component for AquaMind AI Frontend.
Renders hydro-geological irrigation advisories and water deficit statistics from RecommendationResponse payloads.
"""
import streamlit as st
import textwrap
from typing import Dict, Any


def render_water_strategy_card(water_management_data: Dict[str, Any]) -> None:
    """
    Renders structured Water Management Advice card.
    
    Args:
        water_management_data: WaterManagementAdvice JSON dictionary from RecommendationResponse.
    """
    gw_status = str(water_management_data.get("groundwater_status", "Moderate"))
    irrigation_required = bool(water_management_data.get("irrigation_required", True))
    irrigation_strategy = str(water_management_data.get("irrigation_strategy", "Drip irrigation recommended."))
    deficit = float(water_management_data.get("predicted_water_deficit", 0.0))

    # Badge styling based on groundwater status
    status_lower = gw_status.lower()
    if "very deep" in status_lower or "critical" in status_lower or "over-exploited" in status_lower:
        status_color = "#ef4444"
        status_bg = "rgba(239, 68, 68, 0.15)"
        status_border = "rgba(239, 68, 68, 0.3)"
    elif "deep" in status_lower or "semi-critical" in status_lower:
        status_color = "#f59e0b"
        status_bg = "rgba(245, 158, 11, 0.15)"
        status_border = "rgba(245, 158, 11, 0.3)"
    else:
        status_color = "#10b981"
        status_bg = "rgba(16, 185, 129, 0.15)"
        status_border = "rgba(16, 185, 129, 0.3)"

    raw_html = f"""<div class="custom-card" style="border-left: 5px solid {status_color}; margin-bottom: 24px; padding: 20px; background: #1e293b; border-radius: 12px;">
<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
<h4 style="margin: 0; color: #f8fafc; font-size: 1.15rem; font-weight: 700; display: flex; align-items: center; gap: 8px;">
<i class="lucide lucide-droplets" style="color: #38bdf8;"></i> Hydro-Geological Water Resource Strategy
</h4>
<span style="background: {status_bg}; color: {status_color}; border: 1px solid {status_border}; font-weight: 700; padding: 4px 12px; border-radius: 9999px; font-size: 0.85rem;">
{gw_status} Groundwater
</span>
</div>
<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px;">
<div style="background: rgba(255,255,255,0.04); padding: 12px 16px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.08);">
<span style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase; font-weight: 600; display: block; margin-bottom: 2px;">
Predicted Water Deficit
</span>
<strong style="font-size: 1.2rem; color: #38bdf8; font-family: var(--font-mono);">
{deficit:.1f} mm
</strong>
</div>
<div style="background: rgba(255,255,255,0.04); padding: 12px 16px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.08);">
<span style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase; font-weight: 600; display: block; margin-bottom: 2px;">
Supplementary Irrigation
</span>
<strong style="font-size: 1.2rem; color: {'#f59e0b' if irrigation_required else '#4ade80'};">
{'Required' if irrigation_required else 'Not Required'}
</strong>
</div>
</div>
<div style="font-size: 0.92rem; color: #cbd5e1; line-height: 1.6; background: rgba(14, 165, 233, 0.06); padding: 14px 16px; border-radius: 8px; border: 1px solid rgba(14, 165, 233, 0.2);">
<strong style="color: #38bdf8; display: block; margin-bottom: 4px;">Recommended Irrigation Strategy:</strong>
{irrigation_strategy}
</div>
</div>"""

    st.markdown(textwrap.dedent(raw_html).strip(), unsafe_allow_html=True)
