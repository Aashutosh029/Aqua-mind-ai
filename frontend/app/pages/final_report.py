"""
AquaMind AI Final Report Export Page.
Acts as a clean, streamlined export hub displaying only the high-level Assessment Summary,
working PDF Export actions, future export placeholders, and a complete Workflow Reset trigger.
Does NOT duplicate detailed AI Explanation cards.
"""

import datetime
import textwrap
import streamlit as st

from app.components.cards import render_section_header
from app.components.feedback.alerts import render_error_alert
from app.components.feedback.empty_state import render_empty_state
from app.components.layout.page_template import render_base_page
from app.state.session_state import SessionKeys, session_state
from app.utils.pdf_generator import generate_final_comprehensive_report_pdf


def render_page() -> None:
    """
    Renders the minimal Final Report Export view.
    Fulfills Issue 1 (Minimal UI), Issue 2 (Reliable PDF Export), and Issue 3 (Full Workflow Reset).
    """
    render_base_page(
        title="AquaMind AI Assessment Report & Export Center",
        subtitle="Download official decision audit document, export metadata, or initialize a new agricultural assessment.",
        breadcrumbs=["AquaMind AI", "Final Report"],
    )

    recommendation_data = session_state.get(
        SessionKeys.PREDICTION_RESULTS
    ) or session_state.get("recommendation_response")
    ai_report_data = session_state.get("ai_explanation_report") or {}

    if not recommendation_data:
        render_empty_state(
            title="No Active Assessment Data",
            message="No recommendation report found. Please select a district and run an assessment first.",
        )
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button(
                "← Go to Interactive Map & Crop Advisor",
                type="primary",
                use_container_width=True,
            ):
                session_state.set(
                    SessionKeys.SELECTED_PAGE, "crop_recommendation"
                )
                st.rerun()
        return

    # Extract High-Level Summary Metrics
    dist_info = recommendation_data.get("district", {}) or {}
    dist_name = dist_info.get("district_name", "District")
    state_name = dist_info.get("state", "India")

    recs = recommendation_data.get("recommendations", []) or []
    top_rec = recs[0] if recs else {}
    top_crop_name = top_rec.get("crop_name", "N/A").title()
    raw_score = float(top_rec.get("suitability_score", 0.0))
    top_score_pct = raw_score * 100.0 if raw_score <= 1.0 else raw_score

    c_details = top_rec.get("crop_details") or {}
    selected_season = (
        recommendation_data.get("season")
        or c_details.get("season")
        or "Kharif / Any Season"
    )

    water_mgmt = recommendation_data.get("water_management", {}) or {}
    gw_status = (
        water_mgmt.get("groundwater_status")
        or recommendation_data.get("groundwater_context", {}).get(
            "safety_category"
        )
        or "Moderate"
    )

    weather_ctx = recommendation_data.get("weather_context", {}) or {}
    temp_val = float(weather_ctx.get("temperature", 28.0))
    hum_val = float(weather_ctx.get("humidity", 55.0))
    rain_val = float(
        weather_ctx.get("rainfall")
        or dist_info.get("average_rainfall_mm")
        or 250.0
    )
    weather_cond = weather_ctx.get("weather_main") or "Clear"
    weather_summary_line = f"{temp_val:.1f}°C | {hum_val:.0f}% Humidity | {rain_val:.0f} mm Rainfall ({weather_cond})"

    # Assessment Generation Timestamp
    gen_time_str = datetime.datetime.now(datetime.timezone.utc).strftime(
        "%B %d, %Y at %H:%M UTC"
    )

    # -------------------------------------------------------------
    # 1. CLEAN ASSESSMENT SUMMARY CARD (Issue 1)
    # -------------------------------------------------------------
    render_section_header(
        title="Assessment Summary",
        subtitle="Verified assessment parameters and primary recommendation decision",
        icon="file-check-2",
        color="#10b981",
    )

    summary_card_html = f"""<div class='custom-card' style='padding: 24px; background: var(--card-bg); border: 1px solid var(--border-color); border-radius: 12px; margin-bottom: 24px;'>
<div style='display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-color); padding-bottom: 14px; margin-bottom: 16px;'>
<div>
<h3 style='margin: 0; color: var(--text-success); font-size: 1.25rem; font-weight: 700; display: flex; align-items: center; gap: 8px;'>
💧 Assessment Complete: {dist_name}, {state_name}
</h3>
<div style='font-size: 0.82rem; color: var(--text-secondary); margin-top: 4px;'>Generated: {gen_time_str}</div>
</div>
<span style='background: rgba(16, 185, 129, 0.15); color: var(--text-success); border: 1px solid var(--primary-color); padding: 4px 12px; border-radius: 9999px; font-size: 0.8rem; font-weight: 700; text-transform: uppercase;'>
Official Audit Ready
</span>
</div>

<div style='display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 14px;'>
<div style='background: var(--card-bg); border: 1px solid var(--border-color); padding: 14px; border-radius: 8px;'>
<div style='font-size: 0.78rem; color: var(--text-secondary); text-transform: uppercase;'>Target District</div>
<div style='font-size: 1.2rem; font-weight: 700; color: var(--text-primary); margin-top: 2px;'>{dist_name}</div>
</div>

<div style='background: var(--card-bg); border: 1px solid var(--border-color); padding: 14px; border-radius: 8px;'>
<div style='font-size: 0.78rem; color: var(--text-secondary); text-transform: uppercase;'>Recommended Crop</div>
<div style='font-size: 1.2rem; font-weight: 700; color: var(--text-success); margin-top: 2px;'>{top_crop_name}</div>
</div>

<div style='background: var(--card-bg); border: 1px solid var(--border-color); padding: 14px; border-radius: 8px;'>
<div style='font-size: 0.78rem; color: var(--text-secondary); text-transform: uppercase;'>Suitability Score</div>
<div style='font-size: 1.2rem; font-weight: 700; color: var(--text-accent); margin-top: 2px;'>{top_score_pct:.1f}%</div>
</div>

<div style='background: var(--card-bg); border: 1px solid var(--border-color); padding: 14px; border-radius: 8px;'>
<div style='font-size: 0.78rem; color: var(--text-secondary); text-transform: uppercase;'>Selected Season</div>
<div style='font-size: 1.05rem; font-weight: 600; color: var(--text-primary); margin-top: 2px;'>{selected_season}</div>
</div>

<div style='background: var(--card-bg); border: 1px solid var(--border-color); padding: 14px; border-radius: 8px;'>
<div style='font-size: 0.78rem; color: var(--text-secondary); text-transform: uppercase;'>Groundwater Status</div>
<div style='font-size: 1.05rem; font-weight: 600; color: var(--text-warning); margin-top: 2px;'>{gw_status}</div>
</div>

<div style='background: var(--card-bg); border: 1px solid var(--border-color); padding: 14px; border-radius: 8px;'>
<div style='font-size: 0.78rem; color: var(--text-secondary); text-transform: uppercase;'>Weather Summary</div>
<div style='font-size: 0.88rem; font-weight: 500; color: var(--text-secondary); margin-top: 2px;'>{weather_summary_line}</div>
</div>
</div>
</div>"""
    st.markdown(
        textwrap.dedent(summary_card_html).strip(), unsafe_allow_html=True
    )

    # -------------------------------------------------------------
    # 2. EXPORT ACTIONS GRID (Issue 2)
    # -------------------------------------------------------------
    render_section_header(
        title="Export Actions & Report Generation",
        subtitle="Download complete decision report or select future export integrations",
        icon="download",
        color="#38bdf8",
    )

    # Compile PDF Data safely using ReportLab (Issue 2 Fix)
    pdf_bytes = None
    try:
        pdf_bytes = generate_final_comprehensive_report_pdf(
            recommendation_data=recommendation_data,
            ai_report_data=ai_report_data,
        )
    except Exception as pdf_err:
        render_error_alert(f"PDF Generator Notice: {pdf_err}")

    col_exp1, col_exp2, col_exp3, col_exp4 = st.columns(4)

    with col_exp1:
        if pdf_bytes:
            st.download_button(
                label="📥 Download PDF Report",
                data=pdf_bytes,
                file_name=f"AquaMind_Report_{dist_name}.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True,
                key="final_pdf_download_btn",
            )
        else:
            st.button(
                "📥 PDF Generating...", disabled=True, use_container_width=True
            )

    with col_exp2:
        st.button(
            "🖨️ Print (Placeholder)",
            disabled=True,
            use_container_width=True,
            help="Print document export feature coming in future update.",
        )

    with col_exp3:
        st.button(
            "🔗 Share (Placeholder)",
            disabled=True,
            use_container_width=True,
            help="Share report link feature coming in future update.",
        )

    with col_exp4:
        st.button(
            "💾 Download JSON",
            disabled=True,
            use_container_width=True,
            help="Download raw JSON telemetry feature coming in future update.",
        )

    st.markdown(
        "<div style='margin-bottom: 36px;'></div>", unsafe_allow_html=True
    )

    # -------------------------------------------------------------
    # 3. NAVIGATION & WORKFLOW RESET (Issue 3)
    # -------------------------------------------------------------
    col_nav1, col_nav2 = st.columns([1, 1])

    with col_nav1:
        if st.button(
            "← Back to AI Explanation",
            key="final_back_btn",
            type="secondary",
            use_container_width=True,
        ):
            session_state.set(SessionKeys.SELECTED_PAGE, "ai_explanation")
            st.rerun()

    with col_nav2:
        if st.button(
            "🔄 Start New Analysis",
            key="start_new_analysis_btn",
            type="primary",
            use_container_width=True,
        ):
            # Issue 3 Fix: Execute complete application workflow reset
            session_state.reset_assessment_workflow()
            st.rerun()
