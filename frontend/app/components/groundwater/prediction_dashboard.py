"""
Groundwater AI Prediction Dashboard Component for AquaMind AI Frontend.

Module: frontend/app/components/groundwater/prediction_dashboard.py

Renders the complete 7-section Groundwater AI Dashboard displaying:
1. Prediction Summary Header & Risk Summary Card
2. Interactive Analytics & Visualizations (Probability Distribution Bar Chart & Confidence Gauge)
3. Explainable AI (XAI) Feature Importance Chart & Explanation Summary
4. Context-Aware Recommendations
5. Prioritized Action Plan & Priority Timeline
6. Telemetry & Data Quality Metadata Status Card
7. Request Traceability Details & Executive Export Options (JSON, CSV, PDF)

Display values are sourced 100% directly from backend response payloads without frontend calculations.
"""

from typing import Any, Dict, Optional, List, Tuple
import json
import io
import textwrap
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def _format_observation_source(raw_source: Any) -> str:
    """Converts internal raw backend source strings into user-friendly hydrogeological presentation labels."""
    src = str(raw_source or "database").lower()
    if "db" in src or "database" in src or "telemetry" in src or "historical" in src:
        return "Historical Observation Database"
    elif "client" in src or "user" in src or "input" in src:
        return "User-Provided Field Parameter"
    elif "fallback" in src or "imputed" in src:
        return "Estimated Historical Context (Fallback)"
    return "Historical Observation Database"


def _format_xai_value(val: Any, display_name: str) -> str:
    """Formats internal ML feature values to prevent confusing raw signed numbers in reports."""
    if val is None or val == "N/A":
        return "N/A"
    try:
        f_val = float(val)
        lower_name = display_name.lower()
        if "depth" in lower_name or "lag" in lower_name or "level" in lower_name:
            if f_val < 0:
                return f"{abs(f_val):.2f} m bgl (Transformed Feature: {f_val:.2f})"
            return f"{f_val:.2f} m bgl"
        return f"{f_val:.2f} (Model Feature)"
    except (ValueError, TypeError):
        return str(val)


def generate_json_report(prediction_data: Dict[str, Any], request_details: Optional[Dict[str, Any]] = None) -> str:
    """Serializes prediction response payload and request metadata into pretty-printed JSON."""
    raw_source = prediction_data.get("telemetry_source", "database")
    report = {
        "report_title": "AquaMind AI Groundwater Prediction & Risk Report",
        "model_transparency": "This prediction estimates groundwater stress classification using historical observation records and user-specified field parameters evaluated by the AquaMind AI machine learning model.",
        "input_parameters": request_details or {},
        "prediction_outputs": {
            "groundwater_stress_classification": prediction_data.get("prediction", "N/A"),
            "confidence_score": f"{float(prediction_data.get('confidence', 0.0))*100:.1f}%",
            "confidence_tier": (prediction_data.get("explanation") or {}).get("confidence_level", "N/A"),
            "risk_level": (prediction_data.get("recommendation") or {}).get("risk_level", "N/A"),
            "probabilities": prediction_data.get("probabilities") or {},
            "prediction_timestamp": prediction_data.get("prediction_timestamp", "N/A")
        },
        "observation_context": {
            "observation_source": _format_observation_source(raw_source),
            "data_completeness_grade": prediction_data.get("telemetry_quality", "FULL"),
            "fallback_estimation_active": prediction_data.get("fallback_used", False)
        },
        "xai_feature_drivers": prediction_data.get("explanation", {}).get("top_features", []),
        "recommendations": prediction_data.get("recommendation") or {},
        "action_plan": prediction_data.get("action_plan") or {}
    }
    return json.dumps(report, indent=2, default=str)


def generate_csv_report(prediction_data: Dict[str, Any], request_details: Optional[Dict[str, Any]] = None) -> str:
    """Flattens prediction summary, probabilities, telemetry, and actions into tabular CSV format."""
    req = request_details or {}
    exp = prediction_data.get("explanation") or {}
    rec = prediction_data.get("recommendation") or {}
    act = prediction_data.get("action_plan") or {}
    probs = prediction_data.get("probabilities") or {}
    raw_source = prediction_data.get("telemetry_source", "database")

    rows = [
        {"Section": "Input Parameters", "Field": "Target District", "Value": req.get("district", "N/A")},
        {"Section": "Input Parameters", "Field": "Latitude", "Value": req.get("latitude", "N/A")},
        {"Section": "Input Parameters", "Field": "Longitude", "Value": req.get("longitude", "N/A")},
        {"Section": "Input Parameters", "Field": "Input Water Depth (m bgl)", "Value": req.get("current_depth", "N/A")},
        {"Section": "Input Parameters", "Field": "Prediction Timestamp", "Value": prediction_data.get("prediction_timestamp", "N/A")},
        {"Section": "Prediction Outputs", "Field": "Groundwater Stress Classification", "Value": prediction_data.get("prediction", "N/A")},
        {"Section": "Prediction Outputs", "Field": "Confidence Score", "Value": f"{float(prediction_data.get('confidence', 0.0))*100:.1f}%"},
        {"Section": "Prediction Outputs", "Field": "Confidence Tier", "Value": exp.get("confidence_level", "N/A")},
        {"Section": "Prediction Outputs", "Field": "Risk Level", "Value": rec.get("risk_level", "N/A")},
        {"Section": "Prediction Outputs", "Field": "Overall Action Priority", "Value": act.get("overall_priority", "N/A")},
        {"Section": "Observation Context", "Field": "Observation Source", "Value": _format_observation_source(raw_source)},
        {"Section": "Observation Context", "Field": "Data Completeness Grade", "Value": prediction_data.get("telemetry_quality", "N/A")},
        {"Section": "Observation Context", "Field": "Fallback Estimation Active", "Value": prediction_data.get("fallback_used", False)},
        {"Section": "Stress Probabilities", "Field": "Safe", "Value": f"{float(probs.get('Safe', 0.0))*100:.2f}%"},
        {"Section": "Stress Probabilities", "Field": "Semi-Critical", "Value": f"{float(probs.get('Semi-Critical', 0.0))*100:.2f}%"},
        {"Section": "Stress Probabilities", "Field": "Critical", "Value": f"{float(probs.get('Critical', 0.0))*100:.2f}%"},
        {"Section": "Stress Probabilities", "Field": "Over-Exploited", "Value": f"{float(probs.get('Over-Exploited', 0.0))*100:.2f}%"},
    ]

    # Add top features
    top_feats = exp.get("top_features") or []
    for idx, feat in enumerate(top_feats, 1):
        fn = feat.get("display_name", feat.get("feature", f"Feature {idx}"))
        imp = feat.get("importance", 0.0)
        raw_val = feat.get("value", "N/A")
        fmt_val = _format_xai_value(raw_val, fn)
        rows.append({"Section": "XAI Feature Drivers", "Field": f"Rank {idx}: {fn}", "Value": f"Importance: {imp:.1f}%, Value: {fmt_val}"})

    # Add action plan items
    actions = act.get("actions") or []
    for a in actions:
        p = a.get("priority", 1)
        t = a.get("title", "Action")
        timeframe = a.get("timeframe", "N/A")
        rows.append({"Section": "Action Plan", "Field": f"Priority {p}: {t}", "Value": f"Timeframe: {timeframe}"})

    df = pd.DataFrame(rows)
    return df.to_csv(index=False)


def generate_pdf_report(prediction_data: Dict[str, Any], request_details: Optional[Dict[str, Any]] = None) -> bytes:
    """Generates a formatted PDF prediction report document using Matplotlib canvas."""
    req = request_details or {}
    exp = prediction_data.get("explanation") or {}
    rec = prediction_data.get("recommendation") or {}
    act = prediction_data.get("action_plan") or {}
    probs = prediction_data.get("probabilities") or {}
    raw_source = prediction_data.get("telemetry_source", "database")

    buffer = io.BytesIO()
    fig, ax = plt.subplots(figsize=(8.5, 11))
    ax.axis('off')

    # Color definitions
    primary_color = "#1e3a8a"
    accent_color = "#0284c7"
    text_dark = "#1e293b"
    gray_bg = "#f8fafc"

    # Header
    ax.text(0.05, 0.95, "AquaMind AI — Groundwater Intelligence Report", fontsize=18, fontweight='bold', color=primary_color, transform=ax.transAxes)
    ax.text(0.05, 0.925, f"Prediction Timestamp: {prediction_data.get('prediction_timestamp', 'N/A')}", fontsize=9, color="#64748b", transform=ax.transAxes)
    ax.plot([0.05, 0.95], [0.915, 0.915], color=accent_color, linewidth=2, transform=ax.transAxes)

    # Model Methodology
    ax.text(0.05, 0.89, "Model Methodology & Scientific Transparency", fontsize=10, fontweight='bold', color=accent_color, transform=ax.transAxes)
    ax.text(0.05, 0.87, "Estimates groundwater stress classification using historical observation records and user-specified field parameters.", fontsize=8.5, style='italic', color="#475569", transform=ax.transAxes)

    # 1. Location & Input Summary
    ax.text(0.05, 0.83, "1. Input Parameters", fontsize=11, fontweight='bold', color=primary_color, transform=ax.transAxes)
    loc_text = (
        f"District: {req.get('district', 'N/A')}  |  "
        f"Latitude: {req.get('latitude', 'N/A')}°  |  "
        f"Longitude: {req.get('longitude', 'N/A')}°  |  "
        f"Input Depth: {req.get('current_depth', 'N/A')} m bgl"
    )
    ax.text(0.05, 0.805, loc_text, fontsize=9.5, color=text_dark, transform=ax.transAxes, bbox=dict(boxstyle='round,pad=0.5', facecolor=gray_bg, edgecolor='#cbd5e1'))

    # 2. Prediction & Risk Summary
    ax.text(0.05, 0.76, "2. Prediction Outputs & Assessment", fontsize=11, fontweight='bold', color=primary_color, transform=ax.transAxes)
    pred_label = prediction_data.get("prediction", "N/A")
    conf_score = float(prediction_data.get("confidence", 0.0)) * 100.0
    risk_lvl = rec.get("risk_level", "N/A")
    overall_prio = act.get("overall_priority", "N/A")
    conf_lvl = exp.get("confidence_level", "N/A")

    summary_box = (
        f"Groundwater Stress Classification:  {pred_label}\n"
        f"Risk Level:                         {risk_lvl}\n"
        f"Confidence Score:                   {conf_score:.1f}% ({conf_lvl} Tier)\n"
        f"Overall Action Priority:             {overall_prio}\n"
        f"Observation Source:                 {_format_observation_source(raw_source)}"
    )
    ax.text(0.05, 0.655, summary_box, fontsize=9.5, fontfamily='monospace', color=text_dark, transform=ax.transAxes, bbox=dict(boxstyle='round,pad=0.5', facecolor='#e0f2fe', edgecolor='#0284c7'))

    # 3. Probability Distribution Table
    ax.text(0.05, 0.605, "3. Stress Probabilities", fontsize=11, fontweight='bold', color=primary_color, transform=ax.transAxes)
    prob_str = " | ".join([f"{k}: {float(v)*100:.1f}%" for k, v in probs.items()])
    ax.text(0.05, 0.585, prob_str, fontsize=9.5, color=text_dark, transform=ax.transAxes)

    # 4. Explainable AI Features
    ax.text(0.05, 0.545, "4. Explainable AI (XAI) Feature Drivers", fontsize=11, fontweight='bold', color=primary_color, transform=ax.transAxes)
    top_feats = exp.get("top_features", [])
    y_pos = 0.52
    for feat in top_feats[:4]:
        fn = feat.get("display_name", feat.get("feature", "Feature"))
        imp = feat.get("importance", 0.0)
        raw_val = feat.get("value", "N/A")
        fmt_val = _format_xai_value(raw_val, fn)
        ax.text(0.07, y_pos, f"• {fn}: Importance {imp:.1f}% (Value: {fmt_val})", fontsize=9, color=text_dark, transform=ax.transAxes)
        y_pos -= 0.025

    # 5. Executive Recommendation & Action Plan
    ax.text(0.05, y_pos - 0.01, "5. Context Recommendation & Action Plan", fontsize=11, fontweight='bold', color=primary_color, transform=ax.transAxes)
    y_pos -= 0.035
    rec_sum = rec.get("summary", "No recommendation summary.")
    ax.text(0.05, y_pos, f"Executive Summary: {rec_sum}", fontsize=9, style='italic', color='#334155', transform=ax.transAxes, wrap=True)
    y_pos -= 0.04

    actions = act.get("actions", [])
    for a in actions[:3]:
        p = a.get("priority", 1)
        t = a.get("title", "")
        timeframe = a.get("timeframe", "")
        ax.text(0.07, y_pos, f"Priority {p}: {t} (Timeframe: {timeframe})", fontsize=9, fontweight='bold', color=text_dark, transform=ax.transAxes)
        y_pos -= 0.025

    # Footer
    ax.plot([0.05, 0.95], [0.05, 0.05], color="#cbd5e1", linewidth=1, transform=ax.transAxes)
    ax.text(0.05, 0.03, "AquaMind AI System Generated Report — Based on Historical Groundwater Observations & ML Risk Models", fontsize=8, color="#94a3b8", transform=ax.transAxes)

    fig.savefig(buffer, format='pdf', bbox_inches='tight', dpi=150)
    plt.close(fig)
    buffer.seek(0)
    return buffer.getvalue()


def _render_probability_chart(probabilities: Dict[str, float]) -> None:
    """Renders an interactive Plotly horizontal bar chart for stress levels."""
    categories = ["Safe", "Semi-Critical", "Critical", "Over-Exploited"]
    colors = {
        "Safe": "#10b981",
        "Semi-Critical": "#f59e0b",
        "Critical": "#f97316",
        "Over-Exploited": "#ef4444"
    }

    prob_values = [float(probabilities.get(cat, 0.0)) * 100.0 for cat in categories]
    bar_colors = [colors[cat] for cat in categories]
    text_labels = [f"{v:.1f}%" for v in prob_values]

    fig = go.Figure(
        go.Bar(
            x=prob_values,
            y=categories,
            orientation='h',
            marker=dict(color=bar_colors, cornerradius=6),
            text=text_labels,
            textposition='auto',
            textfont=dict(size=12, color='#ffffff', family='Inter, sans-serif'),
            hovertemplate="<b>%{y}</b><br>Probability: %{x:.2f}%<extra></extra>"
        )
    )

    fig.update_layout(
        margin=dict(l=10, r=10, t=10, b=10),
        height=220,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(
            range=[0, 100],
            showgrid=True,
            gridcolor='rgba(128,128,128,0.15)',
            title=dict(text="Probability (%)", font=dict(size=11, color="gray")),
            zeroline=False
        ),
        yaxis=dict(
            autorange="reversed",
            showgrid=False,
            tickfont=dict(size=12, family='Inter, sans-serif')
        ),
        showlegend=False
    )

    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})


def _render_confidence_gauge(confidence_score: float, confidence_level: str) -> None:
    """Renders a Plotly semicircular gauge representing confidence score."""
    conf_pct = round(confidence_score * 100.0, 1)

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=conf_pct,
            number={'suffix': "%", 'font': {'size': 28, 'family': 'Inter, sans-serif'}},
            title={'text': f"Level: <b>{confidence_level}</b>", 'font': {'size': 13, 'family': 'Inter, sans-serif'}},
            gauge={
                'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "gray"},
                'bar': {'color': "#3b82f6"},
                'bgcolor': "rgba(128, 128, 128, 0.1)",
                'bordercolor': "rgba(128, 128, 128, 0.2)",
                'steps': [
                    {'range': [0, 50], 'color': "rgba(239, 68, 68, 0.15)"},
                    {'range': [50, 80], 'color': "rgba(245, 158, 11, 0.15)"},
                    {'range': [80, 100], 'color': "rgba(16, 185, 129, 0.15)"}
                ]
            }
        )
    )

    fig.update_layout(
        margin=dict(l=20, r=20, t=30, b=10),
        height=220,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )

    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})


def _render_xai_feature_chart(top_features: list) -> None:
    """Renders an interactive horizontal bar chart for feature importances."""
    if not top_features:
        st.info("No feature importance data provided in backend response.")
        return

    names = [feat.get("display_name", feat.get("feature", "Feature")) for feat in top_features]
    importances = [float(feat.get("importance", 0.0)) for feat in top_features]
    values = [feat.get("value", "N/A") for feat in top_features]

    names_rev = list(reversed(names))
    importances_rev = list(reversed(importances))
    values_rev = list(reversed(values))

    hover_text = [
        f"<b>{n}</b><br>Importance: {imp:.1f}%<br>Value: {v}"
        for n, imp, v in zip(names_rev, importances_rev, values_rev)
    ]

    fig = go.Figure(
        go.Bar(
            x=importances_rev,
            y=names_rev,
            orientation='h',
            marker=dict(
                color=importances_rev,
                colorscale='Viridis',
                cornerradius=6
            ),
            text=[f"{imp:.1f}%" for imp in importances_rev],
            textposition='auto',
            textfont=dict(size=11, color='#ffffff'),
            hoverinfo='text',
            hovertext=hover_text
        )
    )

    chart_height = max(180, len(top_features) * 45)

    fig.update_layout(
        margin=dict(l=10, r=10, t=10, b=10),
        height=chart_height,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(
            showgrid=True,
            gridcolor='rgba(128,128,128,0.15)',
            title=dict(text="Feature Importance (%)", font=dict(size=11, color="gray")),
            zeroline=False
        ),
        yaxis=dict(
            showgrid=False,
            tickfont=dict(size=12, family='Inter, sans-serif')
        ),
        showlegend=False
    )

    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})


def render_prediction_comparison(pred1: Dict[str, Any], pred2: Dict[str, Any], label1: str = "Prediction A", label2: str = "Prediction B") -> None:
    """Renders a side-by-side comparison between two historical predictions."""
    st.markdown(
        f"<h3 class='section-title flex-align-center gap-sm mb-md'>"
        f"<i class='lucide lucide-git-compare text-primary'></i> Prediction Comparison View"
        f"</h3>",
        unsafe_allow_html=True
    )

    cols = st.columns(2)
    preds = [(pred1, label1, cols[0]), (pred2, label2, cols[1])]

    for data, title_lbl, col in preds:
        with col:
            p_label = data.get("prediction", "Unknown")
            c_score = float(data.get("confidence", 0.0)) * 100.0
            r_level = data.get("recommendation", {}).get("risk_level", "LOW")
            t_quality = data.get("telemetry_quality", "FULL")
            rec_sum = data.get("recommendation", {}).get("summary", "N/A")

            st.markdown(
                textwrap.dedent(f"""
                <div class="custom-card" style="padding: 20px; border-top: 4px solid var(--primary-color);">
                    <h4 style="margin-top: 0; color: var(--primary-color); font-weight: 700;">{title_lbl}</h4>
                    <table style="width: 100%; font-size: 13.5px; line-height: 1.8; color: var(--text-primary);">
                        <tr><td><strong>Stress Classification:</strong></td><td style="text-align: right; font-weight: 700;">{p_label}</td></tr>
                        <tr><td><strong>Risk Level:</strong></td><td style="text-align: right; font-weight: 700;">{r_level}</td></tr>
                        <tr><td><strong>Confidence Score:</strong></td><td style="text-align: right; font-weight: 700;">{c_score:.1f}%</td></tr>
                        <tr><td><strong>Data Completeness:</strong></td><td style="text-align: right; font-weight: 700;">{t_quality}</td></tr>
                    </table>
                    <div style="margin-top: 12px; font-size: 12.5px; color: var(--text-secondary); background: rgba(var(--border-rgb), 0.05); padding: 10px; border-radius: 6px;">
                        <strong>Summary:</strong> {rec_sum}
                    </div>
                </div>
                """).strip().replace('\n', ''),
                unsafe_allow_html=True
            )


def render_prediction_dashboard(
    prediction_data: Dict[str, Any],
    request_details: Optional[Dict[str, Any]] = None
) -> None:
    """
    Renders the unified 7-section Groundwater AI Prediction Dashboard with export tools.

    Parameters
    ----------
    prediction_data : Dict[str, Any]
        Direct backend response dictionary from POST /api/v1/groundwater/predict.
    request_details : Dict[str, Any], optional
        Original input request dictionary (district, latitude, longitude, current_depth).
    """
    if not prediction_data:
        return

    # Extract backend values
    predicted_label = prediction_data.get("prediction", "Unknown")
    confidence_score = float(prediction_data.get("confidence", 0.0) or 0.0)
    conf_pct = round(confidence_score * 100.0, 1)
    probabilities = prediction_data.get("probabilities") or {}

    telemetry_source = str(prediction_data.get("telemetry_source", "Unknown") or "Unknown").title()
    telemetry_quality = str(prediction_data.get("telemetry_quality", "FULL") or "FULL").upper()
    fallback_used = bool(prediction_data.get("fallback_used", False))
    prediction_timestamp = prediction_data.get("prediction_timestamp", "N/A") or "N/A"
    duration_ms = prediction_data.get("prediction_duration_ms", 0.0) or 0.0

    recommendation = prediction_data.get("recommendation") or {}
    risk_level = recommendation.get("risk_level", "LOW") if isinstance(recommendation, dict) else "LOW"
    rec_summary = recommendation.get("summary", "") if isinstance(recommendation, dict) else ""

    explanation = prediction_data.get("explanation") or {}
    confidence_level = explanation.get("confidence_level", "Moderate") if isinstance(explanation, dict) else "N/A"
    explanation_summary = explanation.get("explanation_summary", "") if isinstance(explanation, dict) else ""
    top_features = explanation.get("top_features") or [] if isinstance(explanation, dict) else []

    action_plan = prediction_data.get("action_plan") or {}
    overall_priority = action_plan.get("overall_priority", risk_level) if isinstance(action_plan, dict) else risk_level
    actions = action_plan.get("actions") or [] if isinstance(action_plan, dict) else []
    impl_summary = action_plan.get("implementation_summary", "") if isinstance(action_plan, dict) else ""

    # Status & Risk badge colors
    risk_colors = {
        "LOW": ("#10b981", "rgba(16, 185, 129, 0.15)", "Safe"),
        "MODERATE": ("#f59e0b", "rgba(245, 158, 11, 0.15)", "Semi-Critical"),
        "HIGH": ("#f97316", "rgba(249, 115, 22, 0.15)", "Critical"),
        "VERY_HIGH": ("#ef4444", "rgba(239, 68, 68, 0.15)", "Over-Exploited"),
    }
    badge_color, badge_bg, status_name = risk_colors.get(
        overall_priority.upper(), ("#3b82f6", "rgba(59, 130, 246, 0.15)", predicted_label)
    )

    # Telemetry Quality Grade Colors
    telemetry_grade_colors = {
        "FULL": ("#10b981", "rgba(16, 185, 129, 0.15)"),
        "SUFFICIENT": ("#3b82f6", "rgba(59, 130, 246, 0.15)"),
        "DEGRADED": ("#f59e0b", "rgba(245, 158, 11, 0.15)"),
        "INSUFFICIENT": ("#ef4444", "rgba(239, 68, 68, 0.15)"),
    }
    t_color, t_bg = telemetry_grade_colors.get(telemetry_quality, ("#3b82f6", "rgba(59, 130, 246, 0.15)"))

    formatted_source = _format_observation_source(telemetry_source)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        f"<h2 style='color: var(--text-primary); font-weight: 700; margin-bottom: 4px; display: flex; align-items: center; gap: 10px;'>"
        f"  <i class='lucide lucide-cpu text-primary'></i> Groundwater AI Intelligence Dashboard"
        f"</h2>",
        unsafe_allow_html=True
    )
    st.markdown(
        "<div style='font-size: 13px; color: var(--text-secondary); margin-bottom: 16px; font-style: italic;'>"
        "<i class='lucide lucide-info text-accent'></i> <strong>Model Methodology:</strong> This prediction estimates groundwater stress classification using historical observation records and user-specified field parameters evaluated by the AquaMind AI machine learning model."
        "</div>",
        unsafe_allow_html=True
    )

    # --------------------------------------------------------------------------
    # Section 1 — Prediction Summary & Risk Summary Card
    # --------------------------------------------------------------------------
    st.markdown(
        textwrap.dedent(f"""
        <div class="custom-card mb-lg" style="padding: 24px; border-left: 6px solid {badge_color}; background-color: var(--card-bg);">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 16px; margin-bottom: 16px;">
                <div>
                    <span style="background-color: {badge_bg}; color: {badge_color}; padding: 6px 14px; border-radius: 20px; font-weight: 600; font-size: 13px; text-transform: uppercase; letter-spacing: 0.5px;">
                        Groundwater Stress: {predicted_label}
                    </span>
                    <h3 style="margin-top: 12px; margin-bottom: 4px; font-size: 1.5rem; color: var(--text-primary); font-weight: 700;">
                        Risk Level: {risk_level}
                    </h3>
                </div>
                <div style="text-align: right;">
                    <div style="font-size: 12px; color: var(--text-muted);">Prediction Timestamp</div>
                    <div style="font-size: 14px; font-weight: 600; color: var(--text-primary);">{prediction_timestamp}</div>
                </div>
            </div>

            {f'<div style="background-color: rgba(var(--border-rgb), 0.05); padding: 12px 16px; border-radius: 8px; font-size: 14px; color: var(--text-primary); margin-bottom: 16px; border-left: 3px solid var(--primary-color);"><strong>Executive Summary:</strong> {rec_summary}</div>' if rec_summary else ''}

            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 16px; padding-top: 16px; border-top: 1px solid rgba(128, 128, 128, 0.2);">
                <div>
                    <div style="font-size: 12px; color: var(--text-muted);">Confidence Score</div>
                    <div style="font-size: 1.25rem; font-weight: 700; color: var(--primary-color);">{conf_pct:.1f}% ({confidence_level} Tier)</div>
                </div>
                <div>
                    <div style="font-size: 12px; color: var(--text-muted);">Confidence Level</div>
                    <div style="font-size: 1.25rem; font-weight: 700; color: var(--text-primary);">{confidence_level}</div>
                </div>
                <div>
                    <div style="font-size: 12px; color: var(--text-muted);">Overall Priority</div>
                    <div style="font-size: 1.25rem; font-weight: 700; color: {badge_color};">{overall_priority}</div>
                </div>
                <div>
                    <div style="font-size: 12px; color: var(--text-muted);">Inference Speed</div>
                    <div style="font-size: 1.25rem; font-weight: 700; color: var(--text-primary);">{duration_ms:.1f} ms</div>
                </div>
            </div>
        </div>
        """).strip().replace('\n', ''),
        unsafe_allow_html=True
    )

    # --------------------------------------------------------------------------
    # Section 2 — Analytics & Visualizations (Probability Chart & Confidence Gauge)
    # --------------------------------------------------------------------------
    st.markdown(
        "<h3 class='section-title flex-align-center gap-sm mb-md'>"
        "<i class='lucide lucide-pie-chart text-primary'></i> Analytics & Stress Visualizations"
        "</h3>",
        unsafe_allow_html=True
    )

    col_prob, col_gauge = st.columns([1.3, 1])

    with col_prob:
        st.markdown(
            "<h4 style='color: var(--text-primary); font-weight: 600; margin-bottom: 12px;'>"
            "<i class='lucide lucide-bar-chart-2 text-primary'></i> Stress Probability Distribution"
            "</h4>",
            unsafe_allow_html=True
        )
        _render_probability_chart(probabilities)

    with col_gauge:
        st.markdown(
            "<h4 style='color: var(--text-primary); font-weight: 600; margin-bottom: 12px;'>"
            "<i class='lucide lucide-gauge text-primary'></i> Model Confidence Gauge"
            "</h4>",
            unsafe_allow_html=True
        )
        _render_confidence_gauge(confidence_score, confidence_level)

    # --------------------------------------------------------------------------
    # Section 3 — Explainable AI (XAI) Feature Importance
    # --------------------------------------------------------------------------
    st.markdown(
        "<h3 class='section-title flex-align-center gap-sm mb-md'>"
        "<i class='lucide lucide-brain text-accent'></i> Explainable AI (XAI) Feature Drivers"
        "</h3>",
        unsafe_allow_html=True
    )

    if explanation_summary:
        st.markdown(
            f"<div style='background-color: rgba(var(--border-rgb), 0.08); padding: 14px; border-radius: 8px; font-size: 13.5px; line-height: 1.5; color: var(--text-primary); margin-bottom: 20px; border-left: 4px solid var(--accent-color);'>"
            f"<strong>Explanation Summary:</strong> {explanation_summary}"
            f"</div>",
            unsafe_allow_html=True
        )

    _render_xai_feature_chart(top_features)

    # --------------------------------------------------------------------------
    # Section 4 — Recommendations
    # --------------------------------------------------------------------------
    st.markdown(
        "<h3 class='section-title flex-align-center gap-sm mb-md'>"
        "<i class='lucide lucide-lightbulb text-accent'></i> Context-Aware Recommendations"
        "</h3>",
        unsafe_allow_html=True
    )

    if recommendation:
        r_cols = st.columns(4)
        categories = [
            ("Groundwater Management", recommendation.get("groundwater", []), "droplet", r_cols[0]),
            ("Irrigation Efficiency", recommendation.get("irrigation", []), "waves", r_cols[1]),
            ("Crop Selection", recommendation.get("crop", []), "sprout", r_cols[2]),
            ("Conservation Measures", recommendation.get("conservation", []), "shield-check", r_cols[3]),
        ]

        for cat_title, cat_items, icon_name, col_obj in categories:
            with col_obj:
                st.markdown(
                    f"<div class='custom-card' style='padding: 16px; height: 100%;'>\n"
                    f"  <h5 style='color: var(--text-primary); font-weight: 600; margin-top: 0; margin-bottom: 12px; font-size: 14px;'>"
                    f"    <i class='lucide lucide-{icon_name} text-primary'></i> {cat_title}"
                    f"  </h5>\n"
                    f"  <ul style='padding-left: 16px; margin: 0; color: var(--text-secondary); font-size: 13px; line-height: 1.5;'>\n"
                    + "".join([f"<li style='margin-bottom: 8px;'>{item}</li>" for item in cat_items])
                    + "  </ul>\n"
                    f"</div>",
                    unsafe_allow_html=True
                )

    st.markdown("<br>", unsafe_allow_html=True)

    # --------------------------------------------------------------------------
    # Section 5 — Prioritized Action Plan & Timeline
    # --------------------------------------------------------------------------
    st.markdown(
        "<h3 class='section-title flex-align-center gap-sm mb-md'>"
        "<i class='lucide lucide-list-checks text-success'></i> Action Priority Timeline & Implementation Plan"
        "</h3>",
        unsafe_allow_html=True
    )

    if impl_summary:
        st.markdown(
            f"<div style='margin-bottom: 16px; font-size: 14px; color: var(--text-secondary);'>"
            f"<strong>Implementation Strategy:</strong> {impl_summary}"
            f"</div>",
            unsafe_allow_html=True
        )

    if actions:
        sorted_actions = sorted(actions, key=lambda a: a.get("priority", 99))
        act_cols = st.columns(len(sorted_actions)) if len(sorted_actions) <= 3 else st.columns(3)

        for idx, act in enumerate(sorted_actions):
            target_col = act_cols[idx % len(act_cols)]
            p_val = act.get("priority", idx + 1)
            title = act.get("title", "")
            desc = act.get("description", "")
            urgency = act.get("urgency", "Medium")
            impact = act.get("expected_impact", "Medium")
            timeframe = act.get("timeframe", "Next 30 days")

            is_p1 = (p_val == 1)
            card_border = "3px solid #f59e0b" if is_p1 else "1px solid rgba(128,128,128,0.2)"
            badge_html = "<span style='background-color: #f59e0b; color: #000; padding: 2px 8px; border-radius: 12px; font-size: 11px; font-weight: 700; margin-left: 8px;'>HIGHEST PRIORITY</span>" if is_p1 else ""

            with target_col:
                st.markdown(
                    textwrap.dedent(f"""
                    <div class="custom-card mb-md" style="padding: 18px; border: {card_border}; height: 100%;">
                        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px;">
                            <span style="font-weight: 700; color: var(--primary-color); font-size: 13px;">Priority {p_val} Timeline</span>
                            {badge_html}
                        </div>
                        <h5 style="color: var(--text-primary); font-weight: 700; margin-top: 0; margin-bottom: 8px; font-size: 15px;">
                            {title}
                        </h5>
                        <p style="color: var(--text-secondary); font-size: 13px; line-height: 1.5; margin-bottom: 14px;">
                            {desc}
                        </p>
                        <div style="display: flex; flex-wrap: wrap; gap: 8px; font-size: 11.5px; border-top: 1px solid rgba(128,128,128,0.15); padding-top: 10px;">
                            <span style="background-color: rgba(var(--border-rgb), 0.1); padding: 3px 8px; border-radius: 4px;">Urgency: <strong>{urgency}</strong></span>
                            <span style="background-color: rgba(var(--border-rgb), 0.1); padding: 3px 8px; border-radius: 4px;">Impact: <strong>{impact}</strong></span>
                            <span style="background-color: rgba(var(--border-rgb), 0.1); padding: 3px 8px; border-radius: 4px;">Timeframe: <strong>{timeframe}</strong></span>
                        </div>
                    </div>
                    """).strip().replace('\n', ''),
                    unsafe_allow_html=True
                )

    st.markdown("<br>", unsafe_allow_html=True)

    # --------------------------------------------------------------------------
    # Section 6 — Telemetry Status Card & Section 7 — Request Traceability
    # --------------------------------------------------------------------------
    meta_cols = st.columns([1, 1])

    with meta_cols[0]:
        st.markdown(
            "<h4 style='color: var(--text-primary); font-weight: 600; margin-bottom: 12px;'>"
            "<i class='lucide lucide-database text-primary'></i> Observation Data Quality & Context"
            "</h4>",
            unsafe_allow_html=True
        )
        st.markdown(
            textwrap.dedent(f"""
            <div class="custom-card" style="padding: 16px;">
                <table style="width: 100%; font-size: 13.5px; color: var(--text-primary);">
                    <tr>
                        <td style="padding: 6px 0; color: var(--text-muted);">Observation Source</td>
                        <td style="padding: 6px 0; font-weight: 600; text-align: right;">{formatted_source}</td>
                    </tr>
                    <tr>
                        <td style="padding: 6px 0; color: var(--text-muted);">Data Completeness Grade</td>
                        <td style="padding: 6px 0; font-weight: 600; text-align: right;">
                            <span style="background-color: {t_bg}; color: {t_color}; padding: 3px 10px; border-radius: 12px; font-size: 12px; font-weight: 700;">
                                {telemetry_quality}
                            </span>
                        </td>
                    </tr>
                    <tr>
                        <td style="padding: 6px 0; color: var(--text-muted);">Fallback Estimation Status</td>
                        <td style="padding: 6px 0; font-weight: 600; text-align: right;">{'Fallback Estimation Active' if fallback_used else 'Direct Historical Observations'}</td>
                    </tr>
                </table>
            </div>
            """).strip().replace('\n', ''),
            unsafe_allow_html=True
        )

    with meta_cols[1]:
        st.markdown(
            "<h4 style='color: var(--text-primary); font-weight: 600; margin-bottom: 12px;'>"
            "<i class='lucide lucide-map-pin text-primary'></i> Input Parameter Traceability"
            "</h4>",
            unsafe_allow_html=True
        )
        req_district = request_details.get("district", "N/A") if request_details else "N/A"
        req_lat = request_details.get("latitude", "N/A") if request_details else "N/A"
        req_lng = request_details.get("longitude", "N/A") if request_details else "N/A"
        req_depth = request_details.get("current_depth", "N/A") if request_details else "N/A"

        st.markdown(
            textwrap.dedent(f"""
            <div class="custom-card" style="padding: 16px;">
                <table style="width: 100%; font-size: 13.5px; color: var(--text-primary);">
                    <tr>
                        <td style="padding: 6px 0; color: var(--text-muted);">Target District</td>
                        <td style="padding: 6px 0; font-weight: 600; text-align: right;">{req_district}</td>
                    </tr>
                    <tr>
                        <td style="padding: 6px 0; color: var(--text-muted);">Input Coordinates</td>
                        <td style="padding: 6px 0; font-weight: 600; text-align: right;">{req_lat}, {req_lng}</td>
                    </tr>
                    <tr>
                        <td style="padding: 6px 0; color: var(--text-muted);">Input Water Depth</td>
                        <td style="padding: 6px 0; font-weight: 600; text-align: right;">{req_depth} m bgl</td>
                    </tr>
                </table>
            </div>
            """).strip().replace('\n', ''),
            unsafe_allow_html=True
        )

    # --------------------------------------------------------------------------
    # Section 8 — Executive Export & Report Actions
    # --------------------------------------------------------------------------
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        "<h4 style='color: var(--text-primary); font-weight: 600; margin-bottom: 12px; display: flex; align-items: center; gap: 8px;'>"
        "<i class='lucide lucide-download text-primary'></i> Executive Report & Data Export"
        "</h4>",
        unsafe_allow_html=True
    )

    json_data = generate_json_report(prediction_data, request_details)
    csv_data = generate_csv_report(prediction_data, request_details)
    pdf_data = generate_pdf_report(prediction_data, request_details)

    district_slug = (request_details.get("district", "groundwater") if request_details else "groundwater").lower().replace(" ", "_")

    exp_col1, exp_col2, exp_col3 = st.columns(3)
    with exp_col1:
        st.download_button(
            label="📥 Download JSON Report",
            data=json_data,
            file_name=f"aquamind_prediction_{district_slug}.json",
            mime="application/json",
            use_container_width=True,
            key="btn_download_json"
        )
    with exp_col2:
        st.download_button(
            label="📥 Download CSV Dataset",
            data=csv_data,
            file_name=f"aquamind_prediction_{district_slug}.csv",
            mime="text/csv",
            use_container_width=True,
            key="btn_download_csv"
        )
    with exp_col3:
        st.download_button(
            label="📄 Download PDF Report",
            data=pdf_data,
            file_name=f"aquamind_prediction_{district_slug}.pdf",
            mime="application/pdf",
            use_container_width=True,
            key="btn_download_pdf"
        )
