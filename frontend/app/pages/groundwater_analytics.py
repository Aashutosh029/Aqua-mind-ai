"""
Groundwater Analytics Page View for AquaMind AI.
Visualizes regional aquifer depletion profiles, AI stress predictions, prediction history, and comparison engine.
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
from app.utils.groundwater import normalize_groundwater_category


def render_page() -> None:
    """
    Renders the Groundwater Depletion view.
    """
    token = session_state.auth_token or ""

    from app.components.layout.image_system import render_split_hero_section
    render_split_hero_section(
        image_filename="groundwater.png",
        title="Groundwater & Aquifer Analytics",
        subtitle="Analyze historical groundwater observations, aquifer depletion trends, and AI-driven stress risk classifications across Rajasthan districts.",
        breadcrumbs=["AquaMind AI", "Groundwater Analytics"],
        badge_text="HISTORICAL AQUIFER OBSERVATIONS",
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

    # Pre-fetch district summary for dynamic depth default
    gw_summary = groundwater_service.get_district_summary(district_id, token)

    # --------------------------------------------------------------------------
    # AI GROUNDWATER STRESS PREDICTION CONTROL PANEL (Phase 14.1 & 14.3)
    # --------------------------------------------------------------------------
    from app.components.groundwater.prediction_dashboard import render_prediction_dashboard, render_prediction_comparison
    from app.utils.errors import APIClientError

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        f"<h3 class='section-title flex-align-center gap-sm mb-xs'>"
        f"<i class='lucide lucide-cpu text-primary'></i> Groundwater AI Stress Predictor"
        f"</h3>",
        unsafe_allow_html=True
    )
    monitored_districts_count = overview.get("districts", 33) if overview else 33

    st.markdown(
        """<div style="display: flex; gap: 10px; align-items: center; margin-bottom: 14px; flex-wrap: wrap;">
            <span style="background: rgba(16, 185, 129, 0.15); color: #10b981; border: 1px solid rgba(16, 185, 129, 0.3); padding: 3px 10px; border-radius: 9999px; font-size: 0.78rem; font-weight: 600;">
                ● ML Model Ready
            </span>
            <span style="background: rgba(59, 130, 246, 0.15); color: #3b82f6; border: 1px solid rgba(59, 130, 246, 0.3); padding: 3px 10px; border-radius: 9999px; font-size: 0.78rem; font-weight: 600;">
                Observational Data Available
            </span>
            <span style="background: rgba(148, 163, 184, 0.15); color: #94a3b8; border: 1px solid rgba(148, 163, 184, 0.3); padding: 3px 10px; border-radius: 9999px; font-size: 0.78rem; font-weight: 600;">
                Coverage: """ + str(monitored_districts_count) + """ Districts
            </span>
        </div>""",
        unsafe_allow_html=True
    )

    # Coordinate lookup defaults
    DISTRICT_COORDS = {
        "Ajmer": (26.4499, 74.6399), "Alwar": (27.5530, 76.6346), "Banswara": (23.5461, 74.4349),
        "Baran": (25.1011, 76.5132), "Barmer": (25.7532, 71.4181), "Bharatpur": (27.2170, 77.4895),
        "Bhilwara": (25.3407, 74.6313), "Bikaner": (28.0229, 73.3119), "Bundi": (25.4415, 75.6459),
        "Chittorgarh": (24.8887, 74.6269), "Churu": (28.2900, 74.9600), "Dausa": (26.8932, 76.3364),
        "Dholpur": (26.7025, 77.8934), "Dungarpur": (23.8407, 73.7147), "Hanumangarh": (29.5800, 74.3200),
        "Jaipur": (26.9124, 75.7873), "Jaisalmer": (26.9157, 70.9083), "Jalor": (25.3450, 72.6186),
        "Jhalawar": (24.5968, 76.1624), "Jhunjhunu": (28.1289, 75.3995), "Jodhpur": (26.2389, 73.0243),
        "Karauli": (26.4988, 77.0202), "Kota": (25.2138, 75.8648), "Nagaur": (27.2000, 73.7400),
        "Pali": (25.7713, 73.3237), "Pratapgarh": (24.0300, 74.7800), "Rajsamand": (25.0700, 73.8800),
        "Sawai Madhopur": (25.9928, 76.3686), "Sikar": (27.6094, 75.1398), "Sirohi": (24.8851, 72.8600),
        "Sri Ganganagar": (29.9038, 73.8772), "Tonk": (26.1662, 75.7865), "Udaipur": (24.5854, 73.7125)
    }

    def_lat, def_lng = DISTRICT_COORDS.get(selected_name, (26.9124, 75.7873))

    # Synchronize prediction form widgets when district changes
    _prev_district = st.session_state.get("_gw_prev_district")
    if _prev_district != selected_name:
        st.session_state["_gw_prev_district"] = selected_name
        st.session_state["pred_district_input"] = selected_name
        st.session_state["pred_lat_input"] = def_lat
        st.session_state["pred_lng_input"] = def_lng
        # Reset depth to district's latest observation level when available
        _latest_obs = gw_summary.get("latest_level") if gw_summary and gw_summary.get("latest_level") is not None else gw_summary.get("mean_level", 25.0) if gw_summary else 25.0
        _tel_depth = abs(float(_latest_obs))
        st.session_state["pred_depth_input"] = _tel_depth
        # Clear stale active prediction from previous district
        active_req = st.session_state.get("gw_prediction_request")
        if active_req and active_req.get("district") != selected_name:
            st.session_state.pop("gw_prediction_result", None)
            st.session_state.pop("gw_prediction_request", None)

    _latest_obs = gw_summary.get("latest_level") if gw_summary and gw_summary.get("latest_level") is not None else gw_summary.get("mean_level", 25.0) if gw_summary else 25.0
    _default_depth = abs(float(_latest_obs))

    pcols = st.columns([1, 1, 1, 1])

    with pcols[0]:
        input_district = st.text_input("Target District", value=selected_name, disabled=True, key="pred_district_input")
    with pcols[1]:
        input_lat = st.number_input("Latitude", value=def_lat, format="%.4f", key="pred_lat_input")
    with pcols[2]:
        input_lng = st.number_input("Longitude", value=def_lng, format="%.4f", key="pred_lng_input")
    with pcols[3]:
        input_depth = st.number_input("Current Water Depth (m)", value=_default_depth, min_value=0.1, max_value=200.0, step=0.5, key="pred_depth_input")

    allow_fallback = st.checkbox("Allow Fallback Estimates (if historical observation context is incomplete)", value=True, key="pred_fallback_chk")

    is_submitting = st.session_state.get("is_predicting", False)

    btn_col1, btn_col2 = st.columns([1.5, 3])
    with btn_col1:
        submit_prediction = st.button(
            "⚡ Execute Groundwater AI Prediction",
            type="primary",
            use_container_width=True,
            disabled=is_submitting,
            key="btn_run_gw_prediction"
        )


    if submit_prediction and not is_submitting:
        st.session_state["is_predicting"] = True
        payload = {
            "latitude": float(input_lat),
            "longitude": float(input_lng),
            "rl_msl": 350.0,
            "current_depth": float(input_depth),
            "district": selected_name,
            "allow_fallback_estimates": bool(allow_fallback)
        }

        with st.spinner("Executing Groundwater Stress Prediction & AI Pipeline..."):
            try:
                res = groundwater_service.predict_groundwater_stress(payload, token=token)
                if res and "prediction" in res:
                    st.session_state["gw_prediction_result"] = res
                    st.session_state["gw_prediction_request"] = payload

                    # Append to Session History
                    history = st.session_state.get("gw_prediction_history", [])
                    entry_label = f"{selected_name} ({res.get('prediction', 'Stress')}, Depth: {input_depth}m)"
                    history.append({
                        "id": len(history) + 1,
                        "label": entry_label,
                        "request": payload,
                        "result": res
                    })
                    st.session_state["gw_prediction_history"] = history
                    st.success("Groundwater AI prediction completed successfully!")
                else:
                    st.error("Received incomplete response payload from Groundwater AI service.")
            except APIClientError as err:
                if err.status_code == 422:
                    detail_msg = getattr(err, "message", None) or "Invalid coordinates or depth parameters provided."
                    st.error(f"Validation Notice: {detail_msg}")
                elif err.status_code in (500, 502, 503):
                    st.error("Service Notice: Groundwater AI service is temporarily busy or initializing. Please try again.")
                elif err.status_code == 504:
                    st.error("Timeout Notice: Connection timed out while communicating with AquaMind AI backend.")
                else:
                    st.error(f"API Notice: Unable to complete prediction request (HTTP {err.status_code}).")
            except Exception as e:
                st.error("Service Notice: Unable to complete prediction request. Please try again.")
            finally:
                st.session_state["is_predicting"] = False

    # Placeholder for AI Intelligence Dashboard (appears before history in layout)
    _dashboard_slot = st.empty()

    # --------------------------------------------------------------------------
    # Session History & Prediction Comparison Controls (Phase 14.3)
    # --------------------------------------------------------------------------
    history = st.session_state.get("gw_prediction_history", [])
    if history:
        st.markdown("<br>", unsafe_allow_html=True)
        with st.expander("📜 Session Prediction History & Comparison Engine", expanded=False):
            h_col1, h_col2 = st.columns([1.5, 1])
            with h_col1:
                options = [f"#{item['id']}: {item['label']}" for item in history]
                selected_hist_idx = st.selectbox(
                    "Load Prior Session Prediction Result",
                    range(len(options)),
                    format_func=lambda i: options[i],
                    key="sel_history_prediction"
                )
                if st.button("🔄 Load Selected Session Prediction", key="btn_load_session_hist"):
                    selected_item = history[selected_hist_idx]
                    st.session_state["gw_prediction_result"] = selected_item["result"]
                    st.session_state["gw_prediction_request"] = selected_item["request"]
                    st.success(f"Loaded prediction #{selected_item['id']} from session history.")

            with h_col2:
                if len(history) >= 2:
                    st.markdown("<strong>Side-by-Side Comparison</strong>", unsafe_allow_html=True)
                    cmp_a = st.selectbox("Run A", range(len(options)), index=0, format_func=lambda i: options[i], key="sel_cmp_a")
                    cmp_b = st.selectbox("Run B", range(len(options)), index=len(options)-1, format_func=lambda i: options[i], key="sel_cmp_b")
                    if st.button("⚡ Compare Predictions", key="btn_run_compare"):
                        st.session_state["show_comparison"] = True
                        st.session_state["cmp_item_a"] = history[cmp_a]
                        st.session_state["cmp_item_b"] = history[cmp_b]

    # --------------------------------------------------------------------------
    # Render Dashboard or Comparison (mutually exclusive, never duplicated)
    # --------------------------------------------------------------------------
    if st.session_state.get("show_comparison", False):
        item_a = st.session_state.get("cmp_item_a")
        item_b = st.session_state.get("cmp_item_b")
        if item_a and item_b:
            render_prediction_comparison(
                item_a["result"],
                item_b["result"],
                f"Run #{item_a['id']}: {item_a['request'].get('district')}",
                f"Run #{item_b['id']}: {item_b['request'].get('district')}"
            )
            if st.button("❌ Close Comparison View", key="btn_close_cmp"):
                st.session_state["show_comparison"] = False
    elif "gw_prediction_result" in st.session_state:
        with _dashboard_slot.container():
            render_prediction_dashboard(
                st.session_state["gw_prediction_result"],
                st.session_state.get("gw_prediction_request")
            )

    # 3. Fetch groundwater level details
    from app.components.groundwater.groundwater_error import render_groundwater_error
    from app.components.groundwater.groundwater_charts import render_groundwater_charts

    with st.spinner("Analyzing historical groundwater observations..."):
        # gw_summary already pre-fetched above for dynamic depth default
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

    clean_trends = []
    if trends:
        for t in trends:
            try:
                y = int(t["period"])
                v = float(t["water_level"])
                if v > 0 and not np.isnan(v) and not np.isinf(v):
                    t["year"] = y
                    t["depth"] = v
                    clean_trends.append(t)
            except (ValueError, TypeError, KeyError):
                pass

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

        coeffs, residuals, _, _, _ = np.polyfit(x, y, 1, full=True)
        slope = coeffs[0]

        if len(y) > 2 and len(residuals) > 0:
            ss_tot = np.sum((y - np.mean(y))**2)
            if ss_tot > 0:
                r_squared = 1 - (residuals[0] / ss_tot)

        years_covered = x[-1] - x[0]
        if obs_count < 5 or years_covered < 5 or r_squared < 0.2:
            confidence = "Low (Limited Observations)"
        elif obs_count >= 15 and r_squared > 0.6:
            confidence = "High"
        else:
            confidence = "Moderate"

        if slope > 0.05:
            trend_label = "Groundwater Declining"
            trend_color = "danger"
        elif slope < -0.05:
            trend_label = "Groundwater Recovering"
            trend_color = "success"
        else:
            trend_label = "Stable"
            trend_color = "success"

    if mean_depth != 0.0 or obs_count > 0:
        norm_cat = normalize_groundwater_category("", abs(mean_depth))
        if norm_cat == "Very Deep":
            custom_status = "Very Deep (Critical Risk)"
            status_warning = True
        elif norm_cat == "Deep":
            custom_status = "Deep (Warning)"
            status_warning = True
        elif norm_cat == "Moderate":
            custom_status = "Moderate"
        else:
            custom_status = "Shallow (Healthy)"
    else:
        custom_status = "No Data"

    active_req = st.session_state.get("gw_prediction_request")
    if active_req and active_req.get("district") != selected_name:
        active_req = None
    active_depth = float(active_req.get("current_depth", input_depth)) if (active_req and active_req.get("current_depth") is not None) else (clean_trends[-1]["depth"] if clean_trends else float(input_depth))

    main_cols = st.columns([1.5, 1])

    with main_cols[0]:
        render_aquifer_gauge(
            depth_meters=abs(active_depth),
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

    if clean_trends:
        render_groundwater_charts(clean_trends)
    else:
        st.info("Historical trend data is currently unavailable or invalid for this district.")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        f"<h3 class='section-title flex-align-center gap-sm mb-lg'>"
        f"<i class='lucide lucide-lightbulb text-accent'></i> Scientific Insights & Recommendations"
        f"</h3>",
        unsafe_allow_html=True
    )

    warning_text = ""
    rec_text = ""
    sci_note = "All values represent Depth to Water Below Ground Level (m bgl) derived from historical observation records and user-specified inputs. Predictions are generated by AquaMind AI machine learning models based on historical groundwater patterns."

    if obs_count < 5:
        rec_text = "Limited historical observations. Strong recommendations cannot be provided due to sparse data."
    else:
        if "Healthy" in custom_status or "Moderate" in custom_status:
            if trend_label == "Stable":
                rec_text = "Continue sustainable extraction. The aquifer is currently stable."
            elif trend_label == "Groundwater Recovering":
                rec_text = "Maintain conservation practices. The water table is moving upward."
            elif trend_label == "Groundwater Declining":
                warning_text = f"Although current levels are manageable, the groundwater is declining at {abs(slope):.2f} m/yr. Monitor usage."
                rec_text = "Implement water-saving measures and prepare for seasonal depletion."
        elif "Critical Risk" in custom_status or "Warning" in custom_status:
            if trend_label == "Groundwater Declining":
                warning_text = f"The water table is deep and falling by {abs(slope):.2f} m/yr."
                rec_text = "Reduce groundwater extraction immediately. Increase artificial recharge efforts and monitor monthly."
            elif trend_label == "Groundwater Recovering":
                rec_text = "Early signs of recovery detected. Continue stringent water conservation to restore the deep aquifer."
            else:
                rec_text = "The water table is deep but currently stable. Strict adherence to sustainable extraction is required."

    if warning_text:
        st.markdown(
            f"""<div class="custom-card mb-md" style="padding: 16px; border-left: 5px solid #ef4444; background-color: rgba(239, 68, 68, 0.08);">
                <div style="font-weight: 700; color: #ef4444; margin-bottom: 4px; display: flex; align-items: center; gap: 6px;">
                    <i class="lucide lucide-alert-triangle"></i> Regional Warning
                </div>
                <div style="color: var(--text-primary); font-size: 0.92rem; line-height: 1.5;">{warning_text}</div>
            </div>""",
            unsafe_allow_html=True
        )

    if rec_text:
        st.markdown(
            f"""<div class="custom-card mb-md" style="padding: 16px; border-left: 5px solid #10b981; background-color: rgba(16, 185, 129, 0.08);">
                <div style="font-weight: 700; color: #10b981; margin-bottom: 4px; display: flex; align-items: center; gap: 6px;">
                    <i class="lucide lucide-check-circle"></i> Agronomic Recommendation
                </div>
                <div style="color: var(--text-primary); font-size: 0.92rem; line-height: 1.5;">{rec_text}</div>
            </div>""",
            unsafe_allow_html=True
        )

    st.markdown(
        f"""<div class="custom-card" style="padding: 16px; border-left: 5px solid #3b82f6; background-color: rgba(59, 130, 246, 0.08);">
            <div style="font-weight: 700; color: #3b82f6; margin-bottom: 4px; display: flex; align-items: center; gap: 6px;">
                <i class="lucide lucide-info"></i> Scientific Note
            </div>
            <div style="color: var(--text-secondary); font-size: 0.88rem; line-height: 1.5; font-style: italic;">{sci_note}</div>
        </div>""",
        unsafe_allow_html=True
    )
