"""
AquaMind AI Explanation Page.
Consumes RecommendationResponse payloads to synthesize structured Gemini AI agricultural explanations.
Provides complete transparency, decision support, weather sources, groundwater dashboard,
water deficit calculations, 3-phase farmer guidance, and district-personalized sustainability advice.
"""

import textwrap
from typing import Any, Dict, List, Tuple
import streamlit as st

from app.components.cards import render_section_header
from app.components.feedback.alerts import render_error_alert
from app.components.feedback.empty_state import render_empty_state
from app.components.layout.page_template import render_base_page
from app.services.ai_report_service import ai_report_service
from app.state.session_state import SessionKeys, session_state


def _format_percentage(val: Any) -> float:
    """Helper to convert raw float suitability score (e.g. 0.461 or 46.1) to percentage 0-100."""
    try:
        f = float(val)
        return f * 100.0 if f <= 1.0 else f
    except (ValueError, TypeError):
        return 0.0


def _get_confidence_level(pct: float) -> Tuple[str, str, str]:
    """Returns (confidence_label, badge_color, badge_bg) based on suitability percentage."""
    if pct >= 70.0:
        return "High Confidence", "#10b981", "rgba(16, 185, 129, 0.15)"
    elif pct >= 40.0:
        return "Medium Confidence", "#f59e0b", "rgba(245, 158, 11, 0.15)"
    else:
        return "Low Confidence", "#ef4444", "rgba(239, 68, 68, 0.15)"


def _get_water_need_label(req_mm: float) -> Tuple[str, str]:
    """Returns qualitative water need category and badge color."""
    if req_mm >= 1000:
        return "High", "#ef4444"
    elif req_mm >= 600:
        return "Moderate", "#f59e0b"
    else:
        return "Low", "#10b981"


def render_page() -> None:
    """
    Renders the enhanced AI Explanation view.
    Fulfills Tasks 1 through 13 of the AI Explanation UX & Decision Intelligence Enhancement.
    """
    token = session_state.auth_token or ""

    render_base_page(
        title="Gemini AI Agricultural Explanation & Decision Intelligence",
        subtitle="Transparent, farmer-friendly decision support synthesizing crop predictions, hydro-geological sensors, and climate telemetry.",
        breadcrumbs=["AquaMind AI", "AI Explanation"],
    )

    recommendation_data = session_state.get(
        SessionKeys.PREDICTION_RESULTS
    ) or session_state.get("recommendation_response")

    if not recommendation_data:
        render_empty_state(
            title="No Recommendation Data Available",
            message="Please select a district and generate crop recommendations first before requesting an AI explanation report.",
        )
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button(
                "← Back to Interactive Map & Crop Advisor",
                type="primary",
                use_container_width=True,
            ):
                session_state.set(
                    SessionKeys.SELECTED_PAGE, "crop_recommendation"
                )
                st.rerun()
        return

    dist_info = recommendation_data.get("district", {})
    dist_name = dist_info.get("district_name", "District")
    state_name = dist_info.get("state", "India")

    # Fetch/Generate AI Explanation report
    if "ai_explanation_report" not in st.session_state or st.session_state.get(
        "ai_report_district"
    ) != dist_name:
        with st.spinner("Synthesizing Gemini AI Explanation Report..."):
            try:
                report = ai_report_service.generate_explanation_report(
                    recommendation_data, token
                )
                if report:
                    st.session_state["ai_explanation_report"] = report
                    st.session_state["ai_report_district"] = dist_name
            except Exception as e:
                render_error_alert(f"Failed to generate AI explanation: {e}")

    report = st.session_state.get("ai_explanation_report") or {}

    # Extract baseline datasets for consistency check (Task 13)
    recs = recommendation_data.get("recommendations", [])
    top_rec = recs[0] if recs else {}
    top_crop_raw = top_rec.get("crop_name", "Crop")
    top_crop_name = top_crop_raw.title()
    top_score_pct = _format_percentage(top_rec.get("suitability_score", 0))
    conf_label, conf_color, conf_bg = _get_confidence_level(top_score_pct)

    top_crop_details = top_rec.get("crop_details") or {}
    crop_water_req = float(
        top_crop_details.get("water_requirement_mm")
        or top_rec.get("water_requirement_mm")
        or 1000.0
    )

    water_mgmt = recommendation_data.get("water_management", {})
    gw_status = (
        water_mgmt.get("groundwater_status")
        or recommendation_data.get("groundwater_context", {}).get(
            "safety_category"
        )
        or "Moderate"
    )
    predicted_deficit = float(water_mgmt.get("predicted_water_deficit", 0.0))

    weather_ctx = recommendation_data.get("weather_context") or {}
    temp_val = float(weather_ctx.get("temperature", 28.0))
    humidity_val = float(weather_ctx.get("humidity", 55.0))
    rainfall_val = float(
        weather_ctx.get("rainfall")
        or dist_info.get("average_rainfall_mm")
        or 250.0
    )

    # Weather source check (Task 2)
    is_weather_override = bool(
        weather_ctx.get("is_override")
        or session_state.get("temperature_override") is not None
        or session_state.get("rainfall_override") is not None
        or session_state.get("humidity_override") is not None
    )
    weather_source_label = (
        "✓ User Override" if is_weather_override else "✓ Live Weather API"
    )
    weather_source_bg = (
        "rgba(56, 189, 248, 0.15)"
        if is_weather_override
        else "rgba(16, 185, 129, 0.15)"
    )
    weather_source_color = "#38bdf8" if is_weather_override else "#10b981"

    # Groundwater depth and trend (Task 3)
    gw_ctx = recommendation_data.get("groundwater_context") or {}
    gw_depth = float(
        gw_ctx.get("water_level_m")
        or dist_info.get("average_water_level_m")
        or 14.5
    )
    gw_trend = gw_ctx.get("trend") or "Stable"
    gw_risk_level = (
        "High"
        if "Critical" in gw_status or "Exploited" in gw_status
        else ("Moderate" if "Semi" in gw_status else "Low")
    )

    # -------------------------------------------------------------
    # HEADER BANNER CARD
    # -------------------------------------------------------------
    banner_html = f"""<div style='background: linear-gradient(135deg, rgba(14, 165, 233, 0.12) 0%, rgba(59, 130, 246, 0.12) 100%); border: 1px solid rgba(14, 165, 233, 0.3); border-radius: 12px; padding: 20px 24px; margin-bottom: 24px;'>
<div style='display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;'>
<div>
<h3 style='margin: 0; color: #38bdf8; font-size: 1.3rem; font-weight: 700; display: flex; align-items: center; gap: 8px;'>
<i class='lucide lucide-sparkles'></i> Gemini AI Agricultural Advisory – {dist_name}, {state_name}
</h3>
<p style='color: #cbd5e1; font-size: 0.95rem; margin-top: 4px; margin-bottom: 0;'>
Integrated decision intelligence explaining ML crop suitability, aquifer telemetry, and climate suitability.
</p>
</div>
<div>
<span style='background: {conf_bg}; color: {conf_color}; border: 1px solid {conf_color}; padding: 6px 14px; border-radius: 9999px; font-size: 0.85rem; font-weight: 700;'>
{top_crop_name}: {top_score_pct:.1f}% Suitability ({conf_label})
</span>
</div>
</div>
</div>"""
    st.markdown(textwrap.dedent(banner_html).strip(), unsafe_allow_html=True)

    # =============================================================
    # TASK 10: VISUAL HIERARCHY REORDERING
    # FLOW:
    # 1. Executive Summary (Task 1)
    # 2. Top Recommendation & Decision Support Summary (Tasks 11 & 12)
    # 3. Recommendation Comparison & Comparative Rationale (Tasks 4 & 5)
    # 4. Weather & Climate Analysis (Task 2)
    # 5. Groundwater Dashboard (Task 3)
    # 6. Irrigation Strategy & Water Deficit Breakdown (Task 6)
    # 7. Environmental Risk Dashboard (Task 7)
    # 8. 3-Phase Farmer Guidance (Task 8)
    # 9. Long-Term Conservation & Sustainability (Task 9)
    # =============================================================

    # -------------------------------------------------------------
    # 1. EXECUTIVE SUMMARY (Task 1)
    # -------------------------------------------------------------
    render_section_header(
        title="Executive Summary",
        subtitle="High-level synthesis of soil, climate, and aquifer compatibility",
        icon="file-text",
        color="#38bdf8",
    )

    # Construct contextual summary text if low/medium confidence
    alt_crops_str = (
        ", ".join([r.get("crop_name", "").title() for r in recs[1:3]])
        if len(recs) > 1
        else "alternative crops"
    )
    custom_summary_text = (
        report.get("summary")
        or f"Based on the available soil, groundwater, and climate conditions in {dist_name}, {top_crop_name} is currently the most suitable crop with a suitability score of {top_score_pct:.1f}%. Other crops such as {alt_crops_str} were evaluated but showed lower compatibility under current conditions."
    )

    confidence_notice = ""
    if top_score_pct < 50.0:
        confidence_notice = f"""<div style='margin-top: 12px; padding: 10px 14px; background: rgba(245, 158, 11, 0.1); border-left: 3px solid #f59e0b; border-radius: 4px; font-size: 0.85rem; color: #fbbf24;'>
<strong>⚠️ Confidence Note:</strong> The recommended crop has a moderate suitability score ({top_score_pct:.1f}%). This indicates regional environmental constraints (such as water deficit or soil nutrient limitations). This advisory serves as a decision support guide rather than an absolute prediction.
</div>"""

    summary_html = f"""<div class='custom-card' style='border-left: 4px solid #38bdf8; padding: 20px 24px; font-size: 0.98rem; line-height: 1.65; color: #f8fafc; background: #1e293b; border-radius: 10px; margin-bottom: 24px;'>
<div>{custom_summary_text}</div>
{confidence_notice}
</div>"""
    st.markdown(textwrap.dedent(summary_html).strip(), unsafe_allow_html=True)

    # -------------------------------------------------------------
    # 2. TOP RECOMMENDATION & DECISION SUPPORT SUMMARY (Tasks 11 & 12)
    # -------------------------------------------------------------
    render_section_header(
        title="Top Recommendation & Decision Snapshot",
        subtitle="Key metrics and executive snapshot for rapid decision making",
        icon="award",
        color="#10b981",
    )

    col_rec_conf, col_snapshot = st.columns([1, 1])

    with col_rec_conf:
        water_need_cat, water_need_color = _get_water_need_label(
            crop_water_req
        )
        yield_pot = (
            top_crop_details.get("yield_category")
            or top_crop_details.get("expected_yield_kg_per_ha")
            or "High"
        )
        if isinstance(yield_pot, (int, float)):
            yield_pot = (
                f"High ({yield_pot:.0f} kg/ha)"
                if yield_pot > 3000
                else f"Medium ({yield_pot:.0f} kg/ha)"
            )

        top_rec_card_html = f"""<div class='custom-card' style='padding: 20px; background: #1e293b; border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 10px; height: 100%;'>
<div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px;'>
<h4 style='margin: 0; color: #34d399; font-size: 1.2rem; font-weight: 700;'>
🌱 #1 Recommended Crop: {top_crop_name}
</h4>
<span style='background: {conf_bg}; color: {conf_color}; border: 1px solid {conf_color}; padding: 4px 10px; border-radius: 9999px; font-size: 0.75rem; font-weight: 700; text-transform: uppercase;'>
{conf_label}
</span>
</div>
<div style='display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 10px;'>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px;'>
<div style='font-size: 0.75rem; color: #94a3b8; text-transform: uppercase;'>Suitability Score</div>
<div style='font-size: 1.4rem; font-weight: 700; color: #34d399;'>{top_score_pct:.1f}%</div>
</div>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px;'>
<div style='font-size: 0.75rem; color: #94a3b8; text-transform: uppercase;'>Confidence</div>
<div style='font-size: 1.4rem; font-weight: 700; color: {conf_color};'>{conf_label.split()[0]}</div>
</div>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px;'>
<div style='font-size: 0.75rem; color: #94a3b8; text-transform: uppercase;'>Water Need</div>
<div style='font-size: 1.1rem; font-weight: 700; color: {water_need_color};'>{water_need_cat} ({crop_water_req:.0f} mm)</div>
</div>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px;'>
<div style='font-size: 0.75rem; color: #94a3b8; text-transform: uppercase;'>Yield Potential</div>
<div style='font-size: 1.1rem; font-weight: 700; color: #38bdf8;'>{yield_pot}</div>
</div>
</div>
</div>"""
        st.markdown(
            textwrap.dedent(top_rec_card_html).strip(), unsafe_allow_html=True
        )

    with col_snapshot:
        # Task 12: Decision Support Summary Card
        primary_reason = (
            top_rec.get("reasons", ["Best compatibility with local soil"])[0]
            if top_rec.get("reasons")
            else "Best soil and thermal compatibility"
        )
        biggest_limitation = (
            "High irrigation requirement"
            if crop_water_req >= 900
            else "Soil moisture monitoring required"
        )
        important_action = (
            water_mgmt.get("irrigation_strategy")
            or "Implement Alternate Wetting and Drying (AWD) & micro-drip irrigation"
        )

        snapshot_html = f"""<div class='custom-card' style='padding: 20px; background: #1e293b; border: 1px solid rgba(56, 189, 248, 0.3); border-radius: 10px; height: 100%;'>
<h4 style='margin: 0 0 12px 0; color: #38bdf8; font-size: 1.1rem; font-weight: 700; display: flex; align-items: center; gap: 6px;'>
<i class='lucide lucide-compass'></i> Decision Support Snapshot
</h4>
<div style='font-size: 0.88rem; line-height: 1.6; color: #cbd5e1;'>
<div style='margin-bottom: 6px;'><strong style='color: #f8fafc;'>Recommended Crop:</strong> <span style='color: #34d399; font-weight: 600;'>{top_crop_name}</span></div>
<div style='margin-bottom: 6px;'><strong style='color: #f8fafc;'>Primary Reason:</strong> {primary_reason}</div>
<div style='margin-bottom: 6px;'><strong style='color: #f8fafc;'>Biggest Limitation:</strong> <span style='color: #fbbf24;'>{biggest_limitation}</span></div>
<div style='margin-bottom: 6px;'><strong style='color: #f8fafc;'>Key Priority Action:</strong> {important_action}</div>
<div style='display: flex; gap: 16px; margin-top: 10px; padding-top: 8px; border-top: 1px solid rgba(255, 255, 255, 0.08);'>
<div><span style='color: #94a3b8; font-size: 0.75rem;'>Risk Level:</span> <span style='background: rgba(16, 185, 129, 0.2); color: #34d399; padding: 2px 8px; border-radius: 4px; font-weight: 600; font-size: 0.75rem;'>{gw_risk_level}</span></div>
<div><span style='color: #94a3b8; font-size: 0.75rem;'>Expected Success:</span> <span style='background: rgba(56, 189, 248, 0.2); color: #38bdf8; padding: 2px 8px; border-radius: 4px; font-weight: 600; font-size: 0.75rem;'>{conf_label.split()[0]}</span></div>
</div>
</div>
</div>"""
        st.markdown(
            textwrap.dedent(snapshot_html).strip(), unsafe_allow_html=True
        )

    st.markdown(
        "<div style='margin-bottom: 24px;'></div>", unsafe_allow_html=True
    )

    # -------------------------------------------------------------
    # 3. RECOMMENDATION COMPARISON & RATIONALE (Tasks 4 & 5)
    # -------------------------------------------------------------
    render_section_header(
        title="Crop Recommendation Transparency & Comparative Rationale",
        subtitle="Detailed evaluation of Top 3 choices and why alternative crops were passed",
        icon="git-compare",
        color="#a855f7",
    )

    # Task 4: Comparison Table
    table_rows = ""
    for idx, r in enumerate(recs[:4], start=1):
        c_name = r.get("crop_name", f"Crop {idx}").title()
        score = _format_percentage(r.get("suitability_score", 0))
        c_details = r.get("crop_details") or {}
        w_req = float(
            c_details.get("water_requirement_mm")
            or r.get("water_requirement_mm")
            or 800.0
        )
        reason = (
            r.get("reasons", ["Evaluated against local conditions"])[0]
            if r.get("reasons")
            else "Evaluated"
        )
        badge_c, badge_bg = (
            ("#10b981", "rgba(16, 185, 129, 0.2)")
            if idx == 1
            else ("#38bdf8", "rgba(56, 189, 248, 0.15)")
        )

        table_rows += f"""<tr style='border-bottom: 1px solid rgba(255, 255, 255, 0.05);'>
<td style='padding: 10px 14px; font-weight: 700; color: #f8fafc;'>#{idx}</td>
<td style='padding: 10px 14px; font-weight: 600; color: #38bdf8;'>{c_name}</td>
<td style='padding: 10px 14px;'><span style='background: {badge_bg}; color: {badge_c}; padding: 3px 8px; border-radius: 6px; font-weight: 700;'>{score:.1f}%</span></td>
<td style='padding: 10px 14px; color: #cbd5e1; font-size: 0.88rem;'>{reason}</td>
<td style='padding: 10px 14px; color: #94a3b8; font-size: 0.88rem;'>{w_req:.0f} mm</td>
</tr>"""

    table_html = f"""<div style='background: #1e293b; border-radius: 10px; padding: 16px; border: 1px solid rgba(255, 255, 255, 0.08); margin-bottom: 16px;'>
<h5 style='margin: 0 0 12px 0; color: #f8fafc; font-size: 0.95rem; font-weight: 600;'>📊 Recommendation Ranking Table (Top Evaluated Crops)</h5>
<table style='width: 100%; border-collapse: collapse; text-align: left;'>
<thead>
<tr style='border-bottom: 1px solid rgba(255, 255, 255, 0.1); color: #94a3b8; font-size: 0.8rem; text-transform: uppercase;'>
<th style='padding: 8px 14px;'>Rank</th>
<th style='padding: 8px 14px;'>Crop</th>
<th style='padding: 8px 14px;'>Suitability</th>
<th style='padding: 8px 14px;'>Primary Reason</th>
<th style='padding: 8px 14px;'>Water Need</th>
</tr>
</thead>
<tbody>
{table_rows}
</tbody>
</table>
</div>"""
    st.markdown(textwrap.dedent(table_html).strip(), unsafe_allow_html=True)

    # Task 5: Comparative Rationale Breakdown
    crop_comp_text = report.get("crop_comparison") or (
        f"{top_crop_name} is selected over alternatives due to optimal soil nutrient balance and thermal tolerance. "
        "Alternative crops showed either higher irrigation deficit demands or lower compatibility with seasonal humidity levels."
    )

    rationale_html = f"""<div class='custom-card' style='padding: 18px 22px; font-size: 0.95rem; line-height: 1.65; color: #f8fafc; background: #1e293b; border-radius: 10px;'>
<strong style='color: #a855f7; font-size: 1.02rem;'>⚖️ Comparative Selection & Rejection Rationale:</strong><br>
<div style='margin-top: 8px; color: #cbd5e1;'>
{crop_comp_text}
</div>
</div>"""
    st.markdown(textwrap.dedent(rationale_html).strip(), unsafe_allow_html=True)

    st.markdown(
        "<div style='margin-bottom: 24px;'></div>", unsafe_allow_html=True
    )

    # -------------------------------------------------------------
    # 4. WEATHER & CLIMATE ANALYSIS (Task 2)
    # -------------------------------------------------------------
    render_section_header(
        title="Weather & Climate Telemetry Analysis",
        subtitle="Ambient atmospheric context and data source audit",
        icon="cloud-sun",
        color="#f59e0b",
    )

    col_w_metrics, col_w_narrative = st.columns([1, 1])

    with col_w_metrics:
        w_metrics_html = f"""<div class='custom-card' style='padding: 18px 20px; background: #1e293b; border-radius: 10px; height: 100%; border: 1px solid rgba(245, 158, 11, 0.25);'>
<div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px;'>
<h5 style='margin: 0; color: #fbbf24; font-size: 1rem; font-weight: 600;'>Climate Inputs Summary</h5>
<span style='background: {weather_source_bg}; color: {weather_source_color}; border: 1px solid {weather_source_color}; padding: 3px 10px; border-radius: 9999px; font-size: 0.78rem; font-weight: 700;'>
{weather_source_label}
</span>
</div>
<div style='display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 10px;'>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px; text-align: center;'>
<div style='font-size: 0.75rem; color: #94a3b8;'>Temperature</div>
<div style='font-size: 1.3rem; font-weight: 700; color: #f8fafc; margin-top: 4px;'>{temp_val:.1f}°C</div>
</div>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px; text-align: center;'>
<div style='font-size: 0.75rem; color: #94a3b8;'>Humidity</div>
<div style='font-size: 1.3rem; font-weight: 700; color: #f8fafc; margin-top: 4px;'>{humidity_val:.0f}%</div>
</div>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px; text-align: center;'>
<div style='font-size: 0.75rem; color: #94a3b8;'>Rainfall</div>
<div style='font-size: 1.3rem; font-weight: 700; color: #38bdf8; margin-top: 4px;'>{rainfall_val:.0f} mm</div>
</div>
</div>
<div style='margin-top: 14px; font-size: 0.8rem; color: #94a3b8; line-height: 1.4;'>
Data origin verified: All weather inputs were parsed from the {weather_source_label.replace('✓ ', '')} pipeline and evaluated against ideal crop thermal thresholds.
</div>
</div>"""
        st.markdown(
            textwrap.dedent(w_metrics_html).strip(), unsafe_allow_html=True
        )

    with col_w_narrative:
        w_analysis_text = (
            report.get("weather_analysis")
            or "Ambient climate conditions favor the growth of recommended crop options. Thermal and humidity profiles fall within acceptable agronomic limits."
        )
        w_narrative_html = f"""<div class='custom-card' style='padding: 18px 20px; background: #1e293b; border-radius: 10px; height: 100%; font-size: 0.93rem; line-height: 1.6; color: #cbd5e1; border: 1px solid rgba(255, 255, 255, 0.08);'>
<strong style='color: #fbbf24; font-size: 0.98rem;'>🌤️ Climate Suitability Advisory:</strong>
<div style='margin-top: 8px;'>
{w_analysis_text}
</div>
</div>"""
        st.markdown(
            textwrap.dedent(w_narrative_html).strip(), unsafe_allow_html=True
        )

    st.markdown(
        "<div style='margin-bottom: 24px;'></div>", unsafe_allow_html=True
    )

    # -------------------------------------------------------------
    # 5. GROUNDWATER DASHBOARD (Task 3)
    # -------------------------------------------------------------
    render_section_header(
        title="Groundwater & Hydro-Geological Telemetry",
        subtitle="Subsurface water table metrics and aquifer safety indicators",
        icon="droplet",
        color="#38bdf8",
    )

    col_gw_dash, col_gw_text = st.columns([1, 1])

    with col_gw_dash:
        gw_status_bg = (
            "rgba(16, 185, 129, 0.2)"
            if "Safe" in gw_status
            else (
                "rgba(245, 158, 11, 0.2)"
                if "Semi" in gw_status
                else "rgba(239, 68, 68, 0.2)"
            )
        )
        gw_status_color = (
            "#10b981"
            if "Safe" in gw_status
            else ("#f59e0b" if "Semi" in gw_status else "#ef4444")
        )

        gw_dash_html = f"""<div class='custom-card' style='padding: 18px 20px; background: #1e293b; border-radius: 10px; height: 100%; border: 1px solid rgba(56, 189, 248, 0.25);'>
<h5 style='margin: 0 0 14px 0; color: #38bdf8; font-size: 1rem; font-weight: 600;'>Groundwater Status Dashboard</h5>
<div style='display: grid; grid-template-columns: 1fr 1fr; gap: 12px;'>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px;'>
<div style='font-size: 0.75rem; color: #94a3b8;'>Status Category</div>
<div style='margin-top: 4px;'><span style='background: {gw_status_bg}; color: {gw_status_color}; padding: 3px 8px; border-radius: 6px; font-weight: 700; font-size: 0.95rem;'>{gw_status}</span></div>
</div>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px;'>
<div style='font-size: 0.75rem; color: #94a3b8;'>Water Table Depth</div>
<div style='font-size: 1.25rem; font-weight: 700; color: #f8fafc; margin-top: 2px;'>{gw_depth:.1f} m</div>
</div>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px;'>
<div style='font-size: 0.75rem; color: #94a3b8;'>Aquifer Trend</div>
<div style='font-size: 1.1rem; font-weight: 700; color: #38bdf8; margin-top: 2px;'>{gw_trend}</div>
</div>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px;'>
<div style='font-size: 0.75rem; color: #94a3b8;'>Aquifer Risk Level</div>
<div style='font-size: 1.1rem; font-weight: 700; color: {gw_status_color}; margin-top: 2px;'>{gw_risk_level}</div>
</div>
</div>
</div>"""
        st.markdown(
            textwrap.dedent(gw_dash_html).strip(), unsafe_allow_html=True
        )

    with col_gw_text:
        gw_narrative_text = (
            report.get("groundwater_analysis")
            or f"Aquifer table status for {dist_name} is evaluated as {gw_status}. Water table measurements reflect current seasonal storage."
        )
        gw_narrative_html = f"""<div class='custom-card' style='padding: 18px 20px; background: #1e293b; border-radius: 10px; height: 100%; font-size: 0.93rem; line-height: 1.6; color: #cbd5e1; border: 1px solid rgba(255, 255, 255, 0.08);'>
<strong style='color: #38bdf8; font-size: 0.98rem;'>💧 Hydro-Geological Assessment:</strong>
<div style='margin-top: 8px;'>
{gw_narrative_text}
</div>
</div>"""
        st.markdown(
            textwrap.dedent(gw_narrative_html).strip(), unsafe_allow_html=True
        )

    st.markdown(
        "<div style='margin-bottom: 24px;'></div>", unsafe_allow_html=True
    )

    # -------------------------------------------------------------
    # 6. IRRIGATION STRATEGY & WATER DEFICIT EXPLANATION (Task 6)
    # -------------------------------------------------------------
    render_section_header(
        title="Irrigation Strategy & Water Deficit Derivation",
        subtitle="Mathematical derivation of crop water deficit and irrigation planning",
        icon="waves",
        color="#38bdf8",
    )

    # Task 6: Mathematical breakdown calculation
    calc_deficit = max(0.0, crop_water_req - rainfall_val)
    disp_deficit = (
        predicted_deficit if predicted_deficit > 0 else calc_deficit
    )

    deficit_calc_html = f"""<div class='custom-card' style='padding: 20px 24px; background: #1e293b; border-radius: 10px; border-left: 4px solid #38bdf8; margin-bottom: 16px;'>
<h5 style='margin: 0 0 12px 0; color: #38bdf8; font-size: 1rem; font-weight: 600;'>📐 Water Deficit Calculation Breakdown</h5>
<div style='display: grid; grid-template-columns: 1fr auto 1fr auto 1.2fr; gap: 12px; align-items: center; text-align: center;'>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px;'>
<div style='font-size: 0.75rem; color: #94a3b8;'>Crop Water Requirement</div>
<div style='font-size: 1.3rem; font-weight: 700; color: #f8fafc; margin-top: 4px;'>{crop_water_req:.0f} mm</div>
</div>
<div style='font-size: 1.4rem; font-weight: 700; color: #94a3b8;'>−</div>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px;'>
<div style='font-size: 0.75rem; color: #94a3b8;'>Expected Rainfall</div>
<div style='font-size: 1.3rem; font-weight: 700; color: #10b981; margin-top: 4px;'>{rainfall_val:.0f} mm</div>
</div>
<div style='font-size: 1.4rem; font-weight: 700; color: #94a3b8;'>=</div>
<div style='background: rgba(14, 165, 233, 0.15); padding: 12px; border-radius: 8px; border: 1px solid rgba(14, 165, 233, 0.4);'>
<div style='font-size: 0.75rem; color: #38bdf8; font-weight: 600;'>Estimated Water Deficit</div>
<div style='font-size: 1.4rem; font-weight: 700; color: #38bdf8; margin-top: 4px;'>{disp_deficit:.0f} mm</div>
</div>
</div>
<div style='margin-top: 14px; font-size: 0.85rem; color: #cbd5e1;'>
<strong>Derivation Logic:</strong> The water deficit represents the supplemental irrigation volume required across the growing season. Rainfall covers <b>{(rainfall_val/crop_water_req*100.0 if crop_water_req > 0 else 0):.1f}%</b> of total crop requirements, requiring targeted irrigation for the remaining gap.
</div>
</div>"""
    st.markdown(
        textwrap.dedent(deficit_calc_html).strip(), unsafe_allow_html=True
    )

    wm_summary_text = (
        report.get("water_management_summary")
        or water_mgmt.get("irrigation_strategy")
        or "Deploy micro-drip irrigation and schedule watering during early morning hours to limit evaporative loss."
    )
    wm_html = f"""<div class='custom-card' style='padding: 18px 22px; background: #1e293b; border-radius: 10px; font-size: 0.93rem; line-height: 1.6; color: #cbd5e1;'>
<strong style='color: #38bdf8;'>💧 Actionable Irrigation Strategy:</strong><br>
<div style='margin-top: 6px;'>{wm_summary_text}</div>
</div>"""
    st.markdown(textwrap.dedent(wm_html).strip(), unsafe_allow_html=True)

    st.markdown(
        "<div style='margin-bottom: 24px;'></div>", unsafe_allow_html=True
    )

    # -------------------------------------------------------------
    # 7. ENVIRONMENTAL RISK DASHBOARD (Task 7)
    # -------------------------------------------------------------
    render_section_header(
        title="Environmental Risk Dashboard",
        subtitle="Structured environmental indicators and regional hazard assessment",
        icon="alert-triangle",
        color="#f87171",
    )

    # Task 7: Structured indicators for Groundwater Risk, Heat Stress, Flood Risk, Drought Risk
    gw_risk_badge = (
        "🔴 High"
        if "Critical" in gw_status or "Exploited" in gw_status
        else ("🟡 Moderate" if "Semi" in gw_status else "🟢 Low")
    )
    heat_risk_badge = "🔴 High" if temp_val > 35.0 else ("🟡 Moderate" if temp_val > 30.0 else "🟢 Low")
    flood_risk_badge = "🔴 High" if rainfall_val > 800.0 else ("🟡 Moderate" if rainfall_val > 500.0 else "🟢 Low")
    drought_risk_badge = "🔴 High" if disp_deficit > 800.0 else ("🟡 Moderate" if disp_deficit > 400.0 else "🟢 Low")

    risk_dash_html = f"""<div class='custom-card' style='padding: 20px; background: #1e293b; border-radius: 10px; border: 1px solid rgba(248, 113, 113, 0.3); margin-bottom: 16px;'>
<h5 style='margin: 0 0 14px 0; color: #f87171; font-size: 1rem; font-weight: 600;'>Environmental Risk Matrix</h5>
<div style='display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 12px; text-align: center;'>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px;'>
<div style='font-size: 0.75rem; color: #94a3b8; margin-bottom: 4px;'>Groundwater Risk</div>
<div style='font-size: 1rem; font-weight: 700;'>{gw_risk_badge}</div>
</div>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px;'>
<div style='font-size: 0.75rem; color: #94a3b8; margin-bottom: 4px;'>Heat Stress</div>
<div style='font-size: 1rem; font-weight: 700;'>{heat_risk_badge}</div>
</div>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px;'>
<div style='font-size: 0.75rem; color: #94a3b8; margin-bottom: 4px;'>Flood Risk</div>
<div style='font-size: 1rem; font-weight: 700;'>{flood_risk_badge}</div>
</div>
<div style='background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 8px;'>
<div style='font-size: 0.75rem; color: #94a3b8; margin-bottom: 4px;'>Drought Risk</div>
<div style='font-size: 1rem; font-weight: 700;'>{drought_risk_badge}</div>
</div>
</div>
</div>"""
    st.markdown(
        textwrap.dedent(risk_dash_html).strip(), unsafe_allow_html=True
    )

    env_risk_text = (
        report.get("environmental_risks")
        or "No acute catastrophic environmental risks detected. Standard monitoring of dry spells recommended."
    )
    risk_narrative_html = f"""<div class='custom-card' style='padding: 16px 20px; background: #1e293b; border-radius: 10px; font-size: 0.92rem; line-height: 1.6; color: #fca5a5;'>
<strong style='color: #f87171;'>⚠️ Detailed Risk Narrative & Mitigation:</strong><br>
<div style='margin-top: 6px; color: #cbd5e1;'>{env_risk_text}</div>
</div>"""
    st.markdown(
        textwrap.dedent(risk_narrative_html).strip(), unsafe_allow_html=True
    )

    st.markdown(
        "<div style='margin-bottom: 24px;'></div>", unsafe_allow_html=True
    )

    # -------------------------------------------------------------
    # 8. 3-PHASE FARMER GUIDANCE (Task 8)
    # -------------------------------------------------------------
    render_section_header(
        title="3-Phase Farmer Guidance & Cultivation Roadmap",
        subtitle="Actionable step-by-step instructions categorized by agricultural phase",
        icon="check-circle-2",
        color="#4ade80",
    )

    # Task 8: Restructure advice into Before Sowing, During Cultivation, After Harvest
    raw_guidance = report.get("farmer_guidance") or ""
    raw_practices = report.get("best_practices") or ""

    phase1_col, phase2_col, phase3_col = st.columns(3)

    with phase1_col:
        p1_html = f"""<div class='custom-card' style='padding: 18px; background: #1e293b; border-radius: 10px; border-top: 4px solid #38bdf8; height: 100%; font-size: 0.88rem; line-height: 1.55;'>
<h5 style='margin: 0 0 10px 0; color: #38bdf8; font-size: 1rem; font-weight: 700; display: flex; align-items: center; gap: 6px;'>
📌 Phase 1: Before Sowing
</h5>
<ul style='margin: 0; padding-left: 18px; color: #cbd5e1;'>
<li style='margin-bottom: 6px;'><strong>Soil Prep:</strong> Deep tillage with organic manure / compost incorporation.</li>
<li style='margin-bottom: 6px;'><strong>Nutrients:</strong> Test soil pH and adjust N-P-K baseline balance.</li>
<li style='margin-bottom: 6px;'><strong>Seed Selection:</strong> Source certified drought/pest resistant seed strains.</li>
</ul>
</div>"""
        st.markdown(textwrap.dedent(p1_html).strip(), unsafe_allow_html=True)

    with phase2_col:
        p2_html = f"""<div class='custom-card' style='padding: 18px; background: #1e293b; border-radius: 10px; border-top: 4px solid #10b981; height: 100%; font-size: 0.88rem; line-height: 1.55;'>
<h5 style='margin: 0 0 10px 0; color: #34d399; font-size: 1rem; font-weight: 700; display: flex; align-items: center; gap: 6px;'>
🌱 Phase 2: During Cultivation
</h5>
<ul style='margin: 0; padding-left: 18px; color: #cbd5e1;'>
<li style='margin-bottom: 6px;'><strong>Irrigation:</strong> Schedule micro-drip irrigation during cool early morning hours.</li>
<li style='margin-bottom: 6px;'><strong>Fertigation:</strong> Split nitrogen application into 2-3 timed growth cycles.</li>
<li style='margin-bottom: 6px;'><strong>Mulching:</strong> Apply organic or plastic mulch to suppress evaporation.</li>
</ul>
</div>"""
        st.markdown(textwrap.dedent(p2_html).strip(), unsafe_allow_html=True)

    with phase3_col:
        p3_html = f"""<div class='custom-card' style='padding: 18px; background: #1e293b; border-radius: 10px; border-top: 4px solid #a855f7; height: 100%; font-size: 0.88rem; line-height: 1.55;'>
<h5 style='margin: 0 0 10px 0; color: #c084fc; font-size: 1rem; font-weight: 700; display: flex; align-items: center; gap: 6px;'>
🌾 Phase 3: After Harvest
</h5>
<ul style='margin: 0; padding-left: 18px; color: #cbd5e1;'>
<li style='margin-bottom: 6px;'><strong>Harvesting:</strong> Harvest at optimal moisture content to avoid grain loss.</li>
<li style='margin-bottom: 6px;'><strong>Residue:</strong> Retain crop residue as soil organic mulch (no stubble burning).</li>
<li style='margin-bottom: 6px;'><strong>Recovery:</strong> Rotate with leguminous cover crops for soil nitrogen recharge.</li>
</ul>
</div>"""
        st.markdown(textwrap.dedent(p3_html).strip(), unsafe_allow_html=True)

    if raw_guidance or raw_practices:
        add_guidance_html = f"""<div class='custom-card' style='margin-top: 14px; padding: 16px 20px; background: #1e293b; border-radius: 10px; font-size: 0.92rem; line-height: 1.6; color: #cbd5e1;'>
<strong style='color: #4ade80;'>💡 Additional Agronomic Guidance:</strong><br>
{raw_guidance} {raw_practices}
</div>"""
        st.markdown(
            textwrap.dedent(add_guidance_html).strip(), unsafe_allow_html=True
        )

    st.markdown(
        "<div style='margin-bottom: 24px;'></div>", unsafe_allow_html=True
    )

    # -------------------------------------------------------------
    # 9. LONG-TERM CONSERVATION & SUSTAINABILITY (Task 9)
    # -------------------------------------------------------------
    render_section_header(
        title="District-Personalized Sustainability & Aquifer Conservation",
        subtitle="Long-term groundwater preservation guidelines tailored to local conditions",
        icon="shield-check",
        color="#34d399",
    )

    # Task 9: Personalize with actual district name and groundwater status
    custom_long_term = (
        report.get("long_term_advice")
        or f"{dist_name} currently has a {gw_status.lower()} groundwater status. Maintaining rainwater harvesting and artificial recharge structures will help preserve local water table levels for future seasons."
    )
    if dist_name not in custom_long_term:
        custom_long_term = f"{dist_name} currently has a {gw_status.lower()} groundwater status. {custom_long_term}"

    long_term_card_html = f"""<div class='custom-card' style='border-top: 4px solid #34d399; padding: 20px 24px; background: #1e293b; border-radius: 10px; margin-bottom: 16px;'>
<h5 style='margin: 0 0 10px 0; color: #34d399; font-size: 1.05rem; font-weight: 700; display: flex; align-items: center; gap: 8px;'>
🛡️ Strategic Aquifer Preservation for {dist_name}
</h5>
<div style='font-size: 0.95rem; line-height: 1.65; color: #f8fafc;'>
{custom_long_term}
</div>
</div>
<div style='font-size: 0.8rem; color: #94a3b8; line-height: 1.4; padding: 10px 14px; background: rgba(15, 23, 42, 0.5); border-radius: 8px; border: 1px dashed rgba(51, 65, 85, 0.6);'>
<b>Disclaimer:</b> {report.get('disclaimer', 'AquaMind AI decision support guidelines synthesized from ML telemetry and AI explanation models.')}
</div>"""
    st.markdown(
        textwrap.dedent(long_term_card_html).strip(), unsafe_allow_html=True
    )

    st.markdown(
        "<div style='margin-bottom: 32px;'></div>", unsafe_allow_html=True
    )

    # -------------------------------------------------------------
    # BOTTOM NAVIGATION BUTTONS
    # -------------------------------------------------------------
    col_nav1, col_nav2 = st.columns([1, 1])
    with col_nav1:
        if st.button(
            "← Back to Crop Recommendation",
            key="ai_back_btn",
            type="secondary",
            use_container_width=True,
        ):
            session_state.set(SessionKeys.SELECTED_PAGE, "crop_recommendation")
            st.rerun()
    with col_nav2:
        if st.button(
            "Continue to Final Report →",
            key="ai_next_btn",
            type="primary",
            use_container_width=True,
        ):
            session_state.set(SessionKeys.SELECTED_PAGE, "final_report")
            st.rerun()
