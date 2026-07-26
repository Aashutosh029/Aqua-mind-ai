"""
Crop Recommendation Card Component for AquaMind AI Frontend.
Renders structured JSON RecommendationResponse crop items with suitability meters and metadata.
Uses dedented HTML strings to prevent Streamlit from misinterpreting indented lines as code blocks.
"""
import streamlit as st
import textwrap
from typing import Dict, Any
from app.utils.crop_metadata import CROP_METADATA


def get_suitability_badge_props(score: float) -> Dict[str, str]:
    """
    Returns color, label, and background styling for suitability scores.
    """
    pct = score * 100.0 if score <= 1.0 else score
    if pct >= 70.0:
        return {"label": "HIGH MATCH", "color": "#10b981", "bg": "rgba(16, 185, 129, 0.15)", "border": "rgba(16, 185, 129, 0.3)"}
    elif pct >= 40.0:
        return {"label": "MEDIUM MATCH", "color": "#f59e0b", "bg": "rgba(245, 158, 11, 0.15)", "border": "rgba(245, 158, 11, 0.3)"}
    else:
        return {"label": "LOW MATCH", "color": "#ef4444", "bg": "rgba(239, 68, 68, 0.15)", "border": "rgba(239, 68, 68, 0.3)"}


def render_crop_recommendation_card(crop_data: Dict[str, Any]) -> None:
    """
    Renders visual recommendation card for a single crop recommendation JSON object.
    
    Args:
        crop_data: CropRecommendation JSON dictionary from RecommendationResponse.
    """
    crop_name = str(crop_data.get("crop_name", "Unknown")).title()
    crop_key = str(crop_data.get("crop_name", "")).lower()
    score = float(crop_data.get("suitability_score", 0.0))
    pct = score * 100.0 if score <= 1.0 else score
    
    props = get_suitability_badge_props(score)
    details = crop_data.get("crop_details") or {}
    meta = CROP_METADATA.get(crop_key, {})
    
    # Resolve parameters
    water_req = meta.get("water_requirement") or details.get("water_requirement")
    water_str = f"{water_req:.1f} mm" if water_req is not None else "Standard Regional"
    season = details.get("season") or meta.get("season") or "Kharif/Rabi"
    yield_est = meta.get("expected_yield") or details.get("expected_yield") or "1,200 kg/ha"
    if isinstance(yield_est, (int, float)):
        yield_est = f"{yield_est:.0f} kg/ha"
    
    growing_period = meta.get("growing_period") or "90 - 120 Days"
    soil = meta.get("soil") or "Sandy / Loamy Soil"
    climate = meta.get("climate") or "Semi-Arid Climate"
    
    reasons = crop_data.get("reasons", [])
    if not reasons:
        reasons = ["Compatible with regional N-P-K soil profile and moisture levels."]

    reasons_html = "".join([f"<li style='margin-bottom: 6px; color: #cbd5e1;'>{r}</li>" for r in reasons])

    # Dedent string to ensure ZERO leading spaces so Markdown does NOT treat as code block
    raw_card_html = f"""<div class="custom-card" style="border-left: 5px solid {props['color']}; margin-bottom: 20px; padding: 20px; background: #1e293b; border-radius: 12px; box-shadow: 0 4px 16px rgba(0,0,0,0.2);">
<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px;">
<div>
<h3 style="margin: 0; color: #f8fafc; font-size: 1.35rem; font-weight: 700; display: flex; align-items: center; gap: 8px;">
<i class="lucide lucide-sprout" style="color: {props['color']};"></i> {crop_name}
</h3>
</div>
<div style="display: flex; align-items: center; gap: 10px;">
<span style="background: {props['bg']}; color: {props['color']}; border: 1px solid {props['border']}; font-weight: 700; padding: 4px 12px; border-radius: 9999px; font-size: 0.85rem;">
{props['label']} ({pct:.1f}%)
</span>
</div>
</div>
<div style="width: 100%; background: rgba(255,255,255,0.1); border-radius: 9999px; height: 8px; margin-bottom: 18px; overflow: hidden;">
<div style="width: {pct:.1f}%; background: {props['color']}; height: 100%; border-radius: 9999px;"></div>
</div>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 12px; margin-bottom: 16px; background-color: rgba(255,255,255,0.04); padding: 14px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.08);">
<div>
<span style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase; font-weight: 600; display:block; margin-bottom:2px;">Season</span>
<strong style="color: #f8fafc; font-size: 0.9rem;">{season}</strong>
</div>
<div>
<span style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase; font-weight: 600; display:block; margin-bottom:2px;">Duration</span>
<strong style="color: #f8fafc; font-size: 0.9rem;">{growing_period}</strong>
</div>
<div>
<span style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase; font-weight: 600; display:block; margin-bottom:2px;">Water Demand</span>
<strong style="color: #38bdf8; font-size: 0.9rem;">{water_str}</strong>
</div>
<div>
<span style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase; font-weight: 600; display:block; margin-bottom:2px;">Est. Yield</span>
<strong style="color: #4ade80; font-size: 0.9rem;">{yield_est}</strong>
</div>
<div>
<span style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase; font-weight: 600; display:block; margin-bottom:2px;">Soil Compatibility</span>
<strong style="color: #f8fafc; font-size: 0.9rem;">{soil}</strong>
</div>
</div>
<div style="font-size: 0.9rem; line-height: 1.5;">
<strong style="color: #f8fafc; display: block; margin-bottom: 6px;">Agronomic Justifications:</strong>
<ul style="margin: 0; padding-left: 20px; color: #cbd5e1;">
{reasons_html}
</ul>
</div>
</div>"""

    st.markdown(textwrap.dedent(raw_card_html).strip(), unsafe_allow_html=True)
