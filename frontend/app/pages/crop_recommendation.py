"""
Crop Recommendation Page View for AquaMind AI.
Implements the guided multi-step agricultural assessment wizard and recommendation results.
Redesigned with Season-Aware Recommendation Framework & Region Eligibility Layer.
"""
import streamlit as st
from typing import Dict, Any
from app.components.layout.page_template import render_base_page
from app.components.cards import (
    render_crop_recommendation_card,
    render_water_strategy_card,
    render_alerts_section,
    render_section_header
)
from app.components.visualizations.aquifer_gauge import render_aquifer_gauge
from app.components.feedback.alerts import render_warning_alert
from app.components.feedback.empty_state import render_empty_state
from app.state.session_state import session_state, SessionKeys
from app.services import crop_service, groundwater_service
from app.utils.logger import get_logger

logger = get_logger("aquamind.crop_recommendation")


def init_recommendation_parameters() -> Dict[str, Any]:
    """
    Initializes st.session_state.recommendation_parameters as the single source of truth.
    Guarantees that defaults are created exactly once and never overwritten during reruns.
    """
    if "recommendation_parameters" not in st.session_state:
        st.session_state.recommendation_parameters = {
            "district_id": 1,
            "region": "RAJASTHAN",
            "season": "Kharif",
            "nitrogen": 90.0,
            "phosphorus": 42.0,
            "potassium": 43.0,
            "soil_ph": 6.5,
            "enable_climate_overrides": False,
            "temperature": 28.0,
            "humidity": 50,
            "rainfall": 120.0,
            "developer_mode": False
        }
    if "wizard_step" not in st.session_state:
        st.session_state.wizard_step = None
    if "wizard_goals" not in st.session_state:
        st.session_state.wizard_goals = ["Water Table Scarcity"]
    if "wizard_notes" not in st.session_state:
        st.session_state.wizard_notes = ""
        
    return st.session_state.recommendation_parameters


def sync_recommendation_parameters() -> Dict[str, Any]:
    """
    Synchronizes current Streamlit widget keys into st.session_state.recommendation_parameters.
    Should be invoked before every wizard navigation event.
    """
    params = init_recommendation_parameters()
    
    if "wizard_nitrogen" in st.session_state:
        params["nitrogen"] = float(st.session_state.wizard_nitrogen)
    if "wizard_phosphorus" in st.session_state:
        params["phosphorus"] = float(st.session_state.wizard_phosphorus)
    if "wizard_potassium" in st.session_state:
        params["potassium"] = float(st.session_state.wizard_potassium)
    if "wizard_ph" in st.session_state:
        params["soil_ph"] = float(st.session_state.wizard_ph)
    if "wizard_season" in st.session_state:
        params["season"] = str(st.session_state.wizard_season)
    if "wizard_region" in st.session_state:
        params["region"] = str(st.session_state.wizard_region)
    if "wizard_enable_climate_overrides" in st.session_state:
        params["enable_climate_overrides"] = bool(st.session_state.wizard_enable_climate_overrides)
    if "wizard_temperature" in st.session_state:
        params["temperature"] = float(st.session_state.wizard_temperature)
    if "wizard_humidity" in st.session_state:
        params["humidity"] = int(st.session_state.wizard_humidity)
    if "wizard_rainfall" in st.session_state:
        params["rainfall"] = float(st.session_state.wizard_rainfall)
    if "wizard_developer_mode" in st.session_state:
        params["developer_mode"] = bool(st.session_state.wizard_developer_mode)
        
    district_id = session_state.get(SessionKeys.SELECTED_DISTRICT_ID) or params.get("district_id", 1)
    params["district_id"] = district_id
    
    # Synchronize legacy aliases for compatibility
    st.session_state.nitrogen = params["nitrogen"]
    st.session_state.phosphorus = params["phosphorus"]
    st.session_state.potassium = params["potassium"]
    st.session_state.ph = params["soil_ph"]
    st.session_state.season = params["season"]
    
    return params


def render_progress_bar(active_step: int) -> None:
    """Renders the horizontal multi-step progress bar with high-contrast WCAG AA styling."""
    steps = [
        "Welcome", "Process", 
        "Aquifer", "Parameters", "Results"
    ]
    html_steps = []
    for i, name in enumerate(steps, 1):
        if i == active_step:
            active_class = "active"
            prefix = "●"
            style = "background-color: #2F855A; color: #FFFFFF; border: 1.5px solid #276749; font-weight: 700;"
        elif i < active_step:
            active_class = "completed"
            prefix = "✔"
            style = "background-color: #EAF7EE; color: #1F2937; border: 1.5px solid #B7D9C4; font-weight: 700;"
        else:
            active_class = "upcoming"
            prefix = "○"
            style = "background-color: #F3F4F6; color: #1F2937; border: 1.5px solid #D1D5DB; font-weight: 600;"
            
        html_steps.append(
            f"<span class='wizard-step {active_class}' style='{style} display: inline-block; padding: 6px 14px; border-radius: 6px; font-size: 0.8rem; margin: 3px; white-space: nowrap;'>{prefix} {i}. {name.upper()}</span>"
        )
    
    bar_html = f"""
    <div class="text-center mb-sm" style="font-weight: 700; color: #f8fafc; font-size: 0.95rem;">Step {active_step} of 5</div>
    <div class="wizard-progress-bar" style="display: flex; justify-content: center; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 24px; padding: 12px; background: rgba(255,255,255,0.03); border-radius: 8px; border: 1px solid rgba(255,255,255,0.08);">
        {"".join(html_steps)}
    </div>
    """
    st.markdown(bar_html, unsafe_allow_html=True)


def render_page() -> None:
    """
    Renders the Crop Advisor view with the guided wizard module.
    """
    token = session_state.auth_token or ""
    
    # 2. Initialize Single Source of Truth
    params = init_recommendation_parameters()
    step = st.session_state.wizard_step
    
    if step is None:
        from app.components.layout.image_system import render_split_hero_section
        render_split_hero_section(
            image_filename="crop_recommendation.png",
            title="AI Crop Advisor & Recommendation Engine",
            subtitle="Machine learning classifier recommending optimal high-yield crops based on soil N-P-K chemistry, thermal profile, and aquifer safety.",
            breadcrumbs=["AquaMind AI", "Crop Advisor"],
            badge_text="DECISION INTELLIGENCE",
            alt_text="Crop Advisor Banner",
            image_width_ratio=0.46,
            max_height_px=250,
            margin_bottom="16px"
        )
        
        st.markdown(
            f"<div class='custom-card text-center'>"
            f"<h2 class='section-title text-accent mb-md'>Guided Agricultural Assessment</h2>"
            f"<p class='text-secondary' style='max-width: 600px; margin: 0 auto 24px auto; line-height: 1.6; font-size: 1.05rem;'>"
            f"Start our step-by-step diagnostic advisor. We will walk you through evaluating soil composition, "
            f"assessing regional groundwater levels, and calculating climate-resilient crop recommendations."
            f"</p>"
            f"</div>",
            unsafe_allow_html=True
        )
        
        cols_start = st.columns([1, 1, 1])
        with cols_start[1]:
            if st.button("Start Assessment Wizard", key="wizard_start_btn", type="primary", use_container_width=True):
                st.session_state.wizard_step = 1
                st.rerun()
        return

    # Active Wizard Step Header
    render_base_page(
        title="Crop Advisor & Recommendation Engine",
        subtitle="Submit soil and climate factors to predict optimal crops using our ML Model.",
        breadcrumbs=["AquaMind AI", "Crop Advisor"]
    )

    # 4. Render Step Progress Bar
    render_progress_bar(step)
    
    # 5. Render Step Contents
    if step == 1:
        # Step 1: Welcome
        st.markdown(
            f"<div class='custom-card'>"
            f"<h3 class='section-title text-accent flex-align-center gap-sm mb-lg'>"
            f"<i class='lucide lucide-sprout'></i> Intelligent Crop Advisory Initialization"
            f"</h3>"
            f"<p class='text-primary mb-lg' style='line-height: 1.6; font-size: 1.05rem;'>"
            f"Welcome to the <strong>AquaMind AI Assessment Wizard</strong>. This tool combines your soil chemistry "
            f"measurements with real-time regional hydro-geological data to formulate sustainable, high-yield crop strategies."
            f"</p>"
            f"<div style='display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 24px;'>"
            f"<div style='background-color: rgba(var(--border-rgb), 0.1); padding: 16px; border-radius: var(--radius-md); border-left: 4px solid var(--secondary-color);'>"
            f"<strong style='display: block; margin-bottom: 6px; color: var(--accent-color);'><i class='lucide lucide-flask-conical'></i> Soil Chemistry</strong>"
            f"<span style='font-size: 0.9rem; color: var(--text-secondary);'>We analyze Nitrogen, Phosphorus, Potassium, and pH levels to determine soil suitability.</span>"
            f"</div>"
            f"<div style='background-color: rgba(var(--border-rgb), 0.1); padding: 16px; border-radius: var(--radius-md); border-left: 4px solid var(--primary-color);'>"
            f"<strong style='display: block; margin-bottom: 6px; color: var(--accent-color);'><i class='lucide lucide-droplets'></i> Aquifer Telemetry</strong>"
            f"<span style='font-size: 0.9rem; color: var(--text-secondary);'>We check your district's groundwater depth level to safeguard depleting water resources.</span>"
            f"</div>"
            f"</div>"
            f"<p style='line-height: 1.6; color: var(--text-primary); font-size: 0.95rem; margin-top: 10px;'>"
            f"Click <strong>Next Step</strong> below to inspect the diagnostic process and define your farm parameters."
            f"</p>"
            f"</div>",
            unsafe_allow_html=True
        )
        
    elif step == 2:
        # Step 2: Diagnostic Process Overview
        st.markdown(
            f"<div class='custom-card'>"
            f"<h3 style='font-family: var(--font-display); color: var(--accent-color); display: flex; align-items: center; gap: 8px; margin-bottom: 12px;'>"
            f"<i class='lucide lucide-list'></i> Step 2: Diagnostic Process"
            f"</h3>"
            f"<p style='color: var(--text-secondary); margin-bottom: 28px;'>Here is how our decision support engine calculates results:</p>"
            
            f"<div style='display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 20px;'>"
            
            f"<div class='step-card'>"
            f"<div style='font-size: 2.2rem; color: var(--secondary-color); margin-bottom: 12px;'><i class='lucide lucide-flask-conical'></i></div>"
            f"<strong style='display:block; margin: 8px 0 4px 0; color: var(--text-primary); font-size: 1.05rem;'>1. Soil Input</strong>"
            f"<span style='font-size: 0.85rem; color: var(--text-secondary); line-height: 1.4; display: block;'>We analyze Nitrogen, Phosphorus, Potassium, and pH.</span>"
            f"</div>"
            
            f"<div class='step-card'>"
            f"<div style='font-size: 2.2rem; color: var(--primary-color); margin-bottom: 12px;'><i class='lucide lucide-waves'></i></div>"
            f"<strong style='display:block; margin: 8px 0 4px 0; color: var(--text-primary); font-size: 1.05rem;'>2. Aquifer Safety</strong>"
            f"<span style='font-size: 0.85rem; color: var(--text-secondary); line-height: 1.4; display: block;'>We check the district's groundwater depth level.</span>"
            f"</div>"
            
            f"<div class='step-card'>"
            f"<div style='font-size: 2.2rem; color: var(--accent-color); margin-bottom: 12px;'><i class='lucide lucide-cpu'></i></div>"
            f"<strong style='display:block; margin: 8px 0 4px 0; color: var(--text-primary); font-size: 1.05rem;'>3. Model Prediction</strong>"
            f"<span style='font-size: 0.85rem; color: var(--text-secondary); line-height: 1.4; display: block;'>Our ML classifier suggests the crop with optimal yield.</span>"
            f"</div>"
            
            f"</div>"
            f"</div>",
            unsafe_allow_html=True
        )
        
    elif step == 3:
        # Step 3: Aquifer Scan
        st.markdown(
            f"<div class='custom-card' style='margin-bottom: 24px;'>"
            f"<h3 style='font-family: var(--font-display); color: var(--accent-color); display: flex; align-items: center; gap: 8px; margin-bottom: 8px;'>"
            f"<i class='lucide lucide-droplet'></i> Step 3: Hydro-Geological Scan"
            f"</h3>"
            f"<p style='color: var(--text-secondary); margin: 0px;'>Select your location context to inspect aquifer status before making suggestions.</p>"
            f"</div>",
            unsafe_allow_html=True
        )
        
        from app.utils.location import render_location_selector
        district_id, selected_name = render_location_selector(token, "crop")
        
        session_state.set(SessionKeys.SELECTED_DISTRICT_ID, district_id)
        params["district_id"] = district_id
        
        # Fetch groundwater depth
        gw_data = groundwater_service.get_district_groundwater_level(district_id, token)
        depth_val = gw_data.get("depth_meters") or gw_data.get("water_level") or 15.0
        status_val = gw_data.get("critical_level") or gw_data.get("status") or "Moderate"
        
        # Render gauge
        render_aquifer_gauge(
            depth_meters=abs(float(depth_val)),
            status=str(status_val),
            title=f"Subsurface Aquifer Gauge - {selected_name}"
        )
        
        if "critical" in str(status_val).lower() or "deep" in str(status_val).lower():
            render_warning_alert("Notice: Groundwater levels in this district require micro-irrigation and low-water crop selections.")
            
    elif step == 4:
        # Step 4: Parameters & Overrides Form
        st.markdown(
            f"<div class='custom-card' style='margin-bottom: 24px;'>"
            f"<h3 style='font-family: var(--font-display); color: var(--accent-color); display: flex; align-items: center; gap: 8px; margin-bottom: 8px;'>"
            f"<i class='lucide lucide-sliders'></i> Step 4: Physical Parameters & Season Framework"
            f"</h3>"
            f"<p style='color: var(--text-secondary); margin: 0px;'>Submit soil telemetry, select growing season, and apply ambient climate overrides.</p>"
            f"</div>",
            unsafe_allow_html=True
        )
        
        # Ensure widget keys match single source of truth
        if "wizard_nitrogen" not in st.session_state:
            st.session_state.wizard_nitrogen = float(params.get("nitrogen", 90.0))
        if "wizard_phosphorus" not in st.session_state:
            st.session_state.wizard_phosphorus = float(params.get("phosphorus", 42.0))
        if "wizard_potassium" not in st.session_state:
            st.session_state.wizard_potassium = float(params.get("potassium", 43.0))
        if "wizard_ph" not in st.session_state:
            st.session_state.wizard_ph = float(params.get("soil_ph", 6.5))
        if "wizard_season" not in st.session_state:
            st.session_state.wizard_season = str(params.get("season", "Any Season"))
        if "wizard_region" not in st.session_state:
            st.session_state.wizard_region = str(params.get("region", "RAJASTHAN"))
        if "wizard_enable_climate_overrides" not in st.session_state:
            st.session_state.wizard_enable_climate_overrides = bool(params.get("enable_climate_overrides", False))
        if "wizard_temperature" not in st.session_state:
            st.session_state.wizard_temperature = float(params.get("temperature", 28.0))
        if "wizard_humidity" not in st.session_state:
            st.session_state.wizard_humidity = int(params.get("humidity", 50))
        if "wizard_rainfall" not in st.session_state:
            st.session_state.wizard_rainfall = float(params.get("rainfall", 120.0))

        col_soil1, col_soil2 = st.columns(2)
        with col_soil1:
            st.number_input(
                "Soil Nitrogen Ratio (N)",
                min_value=0.0,
                max_value=300.0,
                step=1.0,
                key="wizard_nitrogen"
            )
            st.caption("Ideal: 50 – 140 kg/ha. Crucial for leaf growth and vegetation.")
            
            st.number_input(
                "Soil Phosphorus Ratio (P)",
                min_value=0.0,
                max_value=300.0,
                step=1.0,
                key="wizard_phosphorus"
            )
            st.caption("Ideal: 30 – 80 kg/ha. Promotes root development and flowering.")

        with col_soil2:
            st.number_input(
                "Soil Potassium Ratio (K)",
                min_value=0.0,
                max_value=300.0,
                step=1.0,
                key="wizard_potassium"
            )
            st.caption("Ideal: 30 – 100 kg/ha. Enhances drought tolerance and crop quality.")
            
            st.slider(
                "Soil pH level",
                min_value=0.0,
                max_value=14.0,
                step=0.1,
                key="wizard_ph"
            )
            st.caption("Ideal: 6.0 – 7.5. Acidic < 6.0 | Alkaline > 7.5.")
            
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Season Selector
        seasons = ["Any Season", "Kharif", "Rabi", "Zaid", "Perennial"]
        current_season = st.session_state.get("wizard_season", params.get("season", "Any Season"))
        season_index = seasons.index(current_season) if current_season in seasons else 0
        
        st.selectbox(
            "Cultivation Season Filter",
            options=seasons,
            index=season_index,
            key="wizard_season",
            help="Choose 'Any Season' to receive recommendations from all supported crops. Choose a specific season (Kharif, Rabi, Zaid, Perennial) to narrow recommendations."
        )
        
        # Ambient Climate Overrides
        st.markdown("<br>", unsafe_allow_html=True)
        with st.expander("Ambient Climate Overrides (Optional)", expanded=st.session_state.get("wizard_enable_climate_overrides", False)):
            st.checkbox("Enable Climate & Weather Overrides", key="wizard_enable_climate_overrides")
            st.number_input("Temperature Override (°C)", min_value=-10.0, max_value=60.0, step=0.5, key="wizard_temperature")
            st.slider("Humidity Override (%)", min_value=0, max_value=100, step=1, key="wizard_humidity")
            st.number_input("Rainfall Override (mm)", min_value=0.0, max_value=2000.0, step=1.0, key="wizard_rainfall")

        # Developer Mode Expander
        st.markdown("<br>", unsafe_allow_html=True)
        with st.expander("🛠️ Developer & Region Testing Mode", expanded=st.session_state.get("wizard_developer_mode", False)):
            st.checkbox("Enable Developer Testing Mode", key="wizard_developer_mode")
            regions = ["RAJASTHAN", "ALL", "KARNATAKA", "MAHARASHTRA", "PUNJAB"]
            curr_reg = st.session_state.get("wizard_region", "RAJASTHAN")
            reg_idx = regions.index(curr_reg) if curr_reg in regions else 0
            st.selectbox("Region Eligibility Scope", options=regions, index=reg_idx, key="wizard_region")
            st.info(f"Current Region: **{st.session_state.get('wizard_region', 'RAJASTHAN')}** | Current Season Filter: **{st.session_state.get('wizard_season', 'Any Season')}**")

        # Synchronize immediately
        sync_recommendation_parameters()
            
    elif step == 5:
        # Step 5: Pure Recommendation Results
        render_section_header(
            title="Step 5: Assessment & Crop Recommendation Results",
            subtitle="Calculated using AquaMind AI ML Prediction Models & Groundwater Telemetry",
            icon="check-circle",
            color="#38bdf8"
        )
        
        results = session_state.get(SessionKeys.PREDICTION_RESULTS) or session_state.get("recommendation_response")
        
        if not results:
            render_empty_state("No Recommendation Results Available", "Please go back to Step 4 and submit soil parameters.")
        else:
            recs = results.get("recommendations", [])
            advice = results.get("water_management", {})
            alerts = results.get("alerts", [])
            
            # 1. Contextual Advisory Guidance Banner
            st.markdown(
                """<div style="background: rgba(16, 185, 129, 0.08); border-left: 4px solid #10b981; padding: 14px 18px; border-radius: 8px; margin-bottom: 20px;">
<strong style="color: #34d399; font-size: 0.95rem; display: block; margin-bottom: 4px;"><i class="lucide lucide-info"></i> Contextual Decision Support Guidance</strong>
<span style="color: #cbd5e1; font-size: 0.88rem; line-height: 1.5;">This advisory integrates live district groundwater telemetry, seasonal precipitation models, soil N-P-K chemistry, and regional agro-climatic zoning rules to formulate your Top 5 sustainable crop choices.</span>
</div>""",
                unsafe_allow_html=True
            )
            
            # 2. Environmental Alerts Component
            if alerts:
                render_section_header(title="Environmental Alerts & Climate Warnings", icon="alert-triangle", color="#f59e0b")
                render_alerts_section(alerts)
                st.markdown("<div style='margin-bottom: 20px;'></div>", unsafe_allow_html=True)

            # 3. Top 5 Recommendation Comparison Table
            from app.components.cards.crop_card import render_top_5_comparison_table
            render_top_5_comparison_table(recs)

            # 4. Recommended Crops Cards List
            render_section_header(title="Ranked Crop Recommendations & Detailed Justifications", icon="sprout", color="#10b981")
            for idx, crop_data in enumerate(recs, 1):
                render_crop_recommendation_card(crop_data, rank_idx=idx)
                
            st.markdown("<div style='margin-bottom: 20px;'></div>", unsafe_allow_html=True)

            # 5. Water Resource Strategy Card
            render_water_strategy_card(advice)

            # Developer Mode Inspection Panel
            if params.get("developer_mode"):
                st.markdown("<br>", unsafe_allow_html=True)
                with st.expander("🔍 Developer Inspection Panel (ML Probabilities & Region Scope)", expanded=True):
                    st.write(f"**Target Region:** `{params.get('region', 'RAJASTHAN')}`")
                    st.write(f"**Season Filter:** `{params.get('season', 'Any Season')}`")
                    st.write(f"**Total Recommendations Returned:** `{len(recs)}`")
                    st.json(results)

        st.markdown("<div style='margin-bottom: 32px;'></div>", unsafe_allow_html=True)

        # Bottom Wizard Action: Back to Step 4 or Continue to AI Explanation
        col_res1, col_res2 = st.columns([1, 1])
        with col_res1:
            if st.button("← Back to Parameters", key="wizard_back_step4", type="secondary", use_container_width=True):
                sync_recommendation_parameters()
                st.session_state.wizard_step = 4
                st.rerun()
        with col_res2:
            if st.button("Continue to AI Explanation →", key="wizard_to_ai_exp_btn", type="primary", use_container_width=True):
                sync_recommendation_parameters()
                session_state.set(SessionKeys.SELECTED_PAGE, "ai_explanation")
                st.rerun()
        return
        
    # Wizard Footer Navigation Buttons (Steps 1 to 4)
    st.markdown("<br><br>", unsafe_allow_html=True)
    col_nav1, col_nav2 = st.columns([1, 1])
    
    with col_nav1:
        if step > 1:
            if st.button("← Back", key="wizard_back_btn", type="secondary", use_container_width=True):
                sync_recommendation_parameters()
                st.session_state.wizard_step = step - 1
                st.rerun()
        elif step == 1:
            if st.button("← Exit Wizard", key="wizard_exit_btn_1", type="secondary", use_container_width=True):
                sync_recommendation_parameters()
                st.session_state.wizard_step = None
                st.rerun()
                
    with col_nav2:
        if step < 5:
            if st.button("Next Step →", key="wizard_next_btn", type="primary", use_container_width=True):
                sync_recommendation_parameters()
                if step == 4:
                    current_params = st.session_state.recommendation_parameters
                    inputs = {
                        "district_id": current_params.get("district_id", 1),
                        "region": current_params.get("region", "RAJASTHAN"),
                        "season": str(current_params.get("season", "Any Season")),
                        "nitrogen": float(current_params.get("nitrogen", 90.0)),
                        "phosphorus": float(current_params.get("phosphorus", 42.0)),
                        "potassium": float(current_params.get("potassium", 43.0)),
                        "ph": float(current_params.get("soil_ph", 6.5)),
                    }
                    if current_params.get("enable_climate_overrides"):
                        inputs["temperature"] = float(current_params.get("temperature", 28.0))
                        inputs["humidity"] = float(current_params.get("humidity", 50))
                        inputs["rainfall"] = float(current_params.get("rainfall", 120.0))

                    logger.info(f"[SEASON FRAMEWORK VERIFICATION] Submitting recommendation payload: {inputs}")

                    with st.spinner("Executing machine learning recommendation..."):
                        try:
                            res = crop_service.predict_crop(inputs, token)
                            session_state.set(SessionKeys.PREDICTION_RESULTS, res)
                            session_state.set("recommendation_response", res)
                            st.session_state.wizard_step = 5
                            st.rerun()
                        except Exception as e:
                            st.error(f"Prediction failed: {e}")
                else:
                    st.session_state.wizard_step = step + 1
                    st.rerun()
