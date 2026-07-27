"""
Groundwater Analytics Page View for AquaMind AI.
Visualizes regional aquifer depletion profiles and extraction warnings.
"""
import streamlit as st
import pandas as pd
import base64
import os
from app.components.layout.page_template import render_base_page
from app.components.visualizations.aquifer_gauge import render_aquifer_gauge
from app.components.cards.metric_card import render_metric_card
from app.state.session_state import session_state, SessionKeys
from app.services import groundwater_service, api_client


def render_page() -> None:
    """
    Renders the Groundwater Depletion view.
    """
    token = session_state.auth_token or ""
    
    from app.components.layout.image_system import render_split_hero_section
    render_split_hero_section(
        image_filename="groundwater.png",
        title="Groundwater & Aquifer Analytics",
        subtitle="Track sub-surface water depth levels, historical extraction trends, and critical aquifer safety risk categorization across Rajasthan districts.",
        breadcrumbs=["AquaMind AI", "Groundwater Analytics"],
        badge_text="SUB-SURFACE TELEMETRY",
        alt_text="Groundwater Analytics Banner",
        image_width_ratio=0.46,
        max_height_px=250
    )

    # Fetch Statewide Overview
    overview = groundwater_service.get_statewide_overview(token)
    if overview:
        st.markdown("<h3 class='section-title'>Statewide Overview</h3>", unsafe_allow_html=True)
        cols = st.columns(4)
        cols[0].metric("Monitored Districts", overview.get("districts", 0))
        cols[1].metric("Monitoring Stations", overview.get("stations", 0))
        cols[2].metric("Average Level", f'{overview.get("average_groundwater_level", 0):.2f}m')
        cols[3].metric("Overall Trend", overview.get("overall_trend", "Unknown"))
        st.markdown("<br>", unsafe_allow_html=True)
    
    # 2. Location Context Selector
    from app.utils.location import render_location_selector
    district_id, selected_name = render_location_selector(token, "groundwater")
    
    # 3. Fetch groundwater level details
    from app.components.groundwater.groundwater_error import render_groundwater_error
    from app.components.groundwater.groundwater_charts import render_groundwater_charts
    
    with st.spinner("Analyzing groundwater telemetry..."):
        gw_summary = groundwater_service.get_district_summary(district_id, token)
        trends = groundwater_service.get_historical_water_trends(district_id, token)
        seasonal = groundwater_service.get_seasonal_recharge(district_id, token)
        readiness = groundwater_service.get_ml_readiness(district_id, token)
        insights = groundwater_service.get_statewide_insights(token)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    if not gw_summary and not trends:
        if selected_name.lower() in ["hanumangarh", "sri ganganagar"]:
            render_groundwater_error(message="Historical telemetry data is currently not available for this district in the central dataset.", is_empty=True)
        else:
            render_groundwater_error(message="No groundwater data available.", is_empty=True)
        return
        
    # --- SCIENTIFIC VALIDATION ENGINE (Regression & Clean) ---
    import numpy as np
    
    # 1. Clean data (Issue 2)
    clean_trends = []
    if trends:
        for t in trends:
            try:
                # Filter nulls, nans, and invalid depths
                y = int(t["period"])
                v = float(t["water_level"])
                if v > 0 and not np.isnan(v) and not np.isinf(v):
                    # Keep entire record for charts
                    t["year"] = y
                    t["depth"] = v
                    clean_trends.append(t)
            except (ValueError, TypeError, KeyError):
                pass
                
    # Sort strictly by year
    clean_trends = sorted(clean_trends, key=lambda x: x["year"])
    
    slope = 0.0
    r_squared = 0.0
    obs_count = len(clean_trends)
    confidence = "Low (Insufficient Data)"
    trend_label = "Stable"
    trend_color = "success"
    mean_depth = gw_summary.get("mean_level", 0.0) if gw_summary else 0.0
    
    if obs_count > 0:
        mean_depth = np.mean([t["depth"] for t in clean_trends])
        
    if obs_count >= 2:
        x = np.array([t["year"] for t in clean_trends])
        y = np.array([t["depth"] for t in clean_trends])
        
        # Linear Regression (Issue 3)
        coeffs, residuals, _, _, _ = np.polyfit(x, y, 1, full=True)
        slope = coeffs[0]  # Positive slope = depth increasing = declining water table
        
        # Calculate R^2
        if len(y) > 2 and len(residuals) > 0:
            ss_tot = np.sum((y - np.mean(y))**2)
            if ss_tot > 0:
                r_squared = 1 - (residuals[0] / ss_tot)
        
        # Confidence logic (Issue 4)
        years_covered = x[-1] - x[0]
        if obs_count < 5 or years_covered < 5 or r_squared < 0.2:
            confidence = "Low (Limited Observations)"
        elif obs_count >= 15 and r_squared > 0.6:
            confidence = "High"
        else:
            confidence = "Moderate"
            
        # Trend Interpretation (Issue 1)
        if slope > 0.05:
            trend_label = "Groundwater Declining"
            trend_color = "danger"
        elif slope < -0.05:
            trend_label = "Groundwater Recovering"
            trend_color = "success"
        else:
            trend_label = "Stable"
            trend_color = "success"
            
    # Custom AquaMind Risk Categories based on Depth (Issue 5 & CGWB rule override)
    custom_status = "Unknown"
    status_warning = False
    
    if mean_depth > 40:
        custom_status = "Very Deep (Critical Risk)"
        status_warning = True
    elif mean_depth > 20:
        custom_status = "Deep (Warning)"
        status_warning = True
    elif mean_depth > 10:
        custom_status = "Moderate"
    elif mean_depth > 0:
        custom_status = "Shallow (Healthy)"
    else:
        custom_status = "No Data"
        
    # Layout splits
    main_cols = st.columns([1.5, 1])
    
    with main_cols[0]:
        render_aquifer_gauge(
            depth_meters=abs(mean_depth),
            status=custom_status,
            title=f"Aquifer Physical Visualization - {selected_name}"
        )
        
    with main_cols[1]:
        st.markdown(
            f"<h3 class='section-title flex-align-center gap-sm mb-lg'>"
            f"<i class='lucide lucide-activity text-primary'></i> District Summary"
            f"</h3>",
            unsafe_allow_html=True
        )
        
        delta_str = f"Trend: {trend_label} ({slope:+.2f} m/yr)" if obs_count >= 2 else "Trend: Unknown"
        
        render_metric_card(
            title="Groundwater Status",
            value=custom_status,
            delta=delta_str,
            delta_severity=trend_color,
            help_text=f"Mean Level: {mean_depth:.2f}m | Confidence: {confidence}",
            icon_class="lucide-activity"
        )
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        if seasonal:
            st.markdown("#### Seasonal Recharge")
            scols = st.columns(3)
            scols[0].metric("Pre-Monsoon", f'{seasonal.get("pre_monsoon", 0):.2f}m')
            scols[1].metric("Post-Monsoon", f'{seasonal.get("post_monsoon", 0):.2f}m')
            scols[2].metric("Recharge", f'{seasonal.get("seasonal_recharge", 0):.2f}m')
            
        if readiness:
            st.markdown("#### ML Readiness")
            rcols = st.columns(3)
            rcols[0].metric("Coverage", f'{readiness.get("coverage", 0):.1f}%')
            rcols[1].metric("Confidence", readiness.get("confidence", "Unknown"))
            rcols[2].metric("ML Ready", "Yes" if readiness.get("ml_ready") else "No")
            
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    # 4. Historical Trends Analysis (Issue 8)
    if clean_trends:
        render_groundwater_charts(clean_trends) 
    else:
        st.info("Historical trend data is currently unavailable or invalid for this district.")
    
    # 5. Automated Insights & Dynamic Recommendations (Issue 7)
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        f"<h3 class='section-title flex-align-center gap-sm mb-lg'>"
        f"<i class='lucide lucide-lightbulb text-accent'></i> Scientific Insights & Recommendations"
        f"</h3>",
        unsafe_allow_html=True
    )
    
    insights_list = []
    
    # Dynamic text based on rules
    if obs_count < 5:
        insights_list.append("<strong>Limited historical observations.</strong> Strong recommendations cannot be provided due to sparse data.")
    else:
        if "Healthy" in custom_status or "Moderate" in custom_status:
            if trend_label == "Stable":
                insights_list.append("<strong>Recommendation:</strong> Continue sustainable extraction. The aquifer is currently stable.")
            elif trend_label == "Groundwater Recovering":
                insights_list.append("<strong>Recommendation:</strong> Maintain conservation practices. The water table is moving upward.")
            elif trend_label == "Groundwater Declining":
                insights_list.append(f"<strong>Warning:</strong> Although current levels are manageable, the groundwater is declining at {abs(slope):.2f} m/yr. Monitor usage.")
        elif "Critical Risk" in custom_status or "Warning" in custom_status:
            if trend_label == "Groundwater Declining":
                insights_list.append(f"<strong>Critical Recommendation:</strong> Reduce groundwater extraction immediately. The water table is deep and falling by {abs(slope):.2f} m/yr. Increase artificial recharge efforts and monitor monthly.")
            elif trend_label == "Groundwater Recovering":
                insights_list.append("<strong>Recommendation:</strong> Early signs of recovery detected. Continue stringent water conservation to restore the deep aquifer.")
            else:
                insights_list.append("<strong>Recommendation:</strong> The water table is deep but currently stable. Strict adherence to sustainable extraction is required.")
                
        # Clarify metrics (Issue 9)
        insights_list.append("<em>Note: All metrics reflect Depth to Water Below Ground Level (mbgl). An increasing value indicates the water table is moving downward (depletion). Categories represent AquaMind AI risk models, not official resource classifications.</em>")
        
    insights_html = "".join([f"<li style='margin-bottom: 12px;'>{ins}</li>" for ins in insights_list])
    
    html_panel = f"""
    <div class="custom-card" style="padding: 24px; border-left: 5px solid var(--accent-color); background-color: rgba(var(--border-rgb), 0.05);">
        <ul style="margin: 0; padding-left: 20px; color: var(--text-primary); font-size: 0.95rem; line-height: 1.6;">
            {insights_html}
        </ul>
    </div>
    """
    st.markdown(html_panel.replace('\n', ''), unsafe_allow_html=True)

