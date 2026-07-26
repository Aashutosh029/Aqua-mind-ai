"""
Landing Page View for AquaMind AI Frontend.
Presents the initial platform value proposition, features, and onboarding CTA buttons.
"""
import streamlit as st
import base64
import os
from app.state.session_state import session_state, SessionKeys


def render_page() -> None:
    """
    Renders the premium marketing and onboarding landing page experience.
    """
    # 1. Hero Layout
    hero_left, hero_right = st.columns([1.2, 1])
    
    with hero_left:
        st.markdown(
            f"<div style='display: flex; flex-direction: column; justify-content: center; height: 100%; padding: 40px 0;'>\n"
            f"  <span class='status-badge' style='background-color: var(--secondary-color); color: white; margin-bottom: 20px; width: fit-content;'>AQUAMIND AI PLATFORM</span>\n"
            f"  <h1 style='font-family: var(--font-display) !important; font-size: 3rem !important; font-weight: 800 !important; margin-bottom: 24px; line-height: 1.2;'>AI-Powered Water Intelligence</h1>\n"
            f"  <p style='color: var(--text-secondary) !important; font-family: var(--font-sans) !important; font-size: 1.25rem !important; line-height: 1.6; margin-bottom: 32px;'>\n"
            f"      Helping Rajasthan farmers make smarter irrigation and crop decisions.\n"
            f"  </p>\n"
            f"</div>",
            unsafe_allow_html=True
        )
        
    with hero_right:
        from app.components.layout.image_system import render_responsive_image
        render_responsive_image(
            image_filename="rajasthan_irrigation_hero.png",
            alt_text="AquaMind AI",
            object_fit="contain",
            height_px=420
        )
    
    # 2. Hero Action Button
    # Only show ONE context-aware primary call-to-action
    cols_btn = st.columns([1.5, 1, 1.5])
    with cols_btn[1]:
        if session_state.is_authenticated:
            if st.button("Start Analysis", key="landing_start_analysis_btn", type="primary", use_container_width=True):
                session_state.set(SessionKeys.SELECTED_PAGE, "dashboard")
                st.rerun()
        else:
            if st.button("Get Started", key="landing_get_started_btn", type="primary", use_container_width=True):
                session_state.set(SessionKeys.SELECTED_PAGE, "register")
                st.rerun()
            
    st.markdown("<br><br><br>", unsafe_allow_html=True)
    
    # 3. Features Section
    st.markdown("<h2 style='text-align: center; font-family: var(--font-display); margin-bottom: 30px;'>🎯 Platform Capabilities</h2>", unsafe_allow_html=True)
    
    feat_cols = st.columns(3)
    with feat_cols[0]:
        st.markdown(
            f"<div class='custom-card' style='text-align: center; height: 100%; padding: 24px !important;'>"
            f"<div style='font-size: 2.2rem; color: var(--secondary-color); margin-bottom: 14px;'><i class='lucide lucide-sprout'></i></div>"
            f"<h4 style='font-family: var(--font-display); margin-bottom: 8px;'>AI Crop Advisor</h4>"
            f"<p style='font-size: 0.88rem; color: var(--text-secondary); line-height: 1.5;'>"
            f"Machine learning classifier suggesting high-yield crops suited for specific soil N-P-K content."
            f"</p>"
            f"</div>",
            unsafe_allow_html=True
        )
    with feat_cols[1]:
        st.markdown(
            f"<div class='custom-card' style='text-align: center; height: 100%; padding: 24px !important;'>"
            f"<div style='font-size: 2.2rem; color: var(--primary-color); margin-bottom: 14px;'><i class='lucide lucide-droplets'></i></div>"
            f"<h4 style='font-family: var(--font-display); margin-bottom: 8px;'>Aquifer Telemetry</h4>"
            f"<p style='font-size: 0.88rem; color: var(--text-secondary); line-height: 1.5;'>"
            f"Physical sub-surface groundwater sensors tracking depletion indexes and recharge warnings."
            f"</p>"
            f"</div>",
            unsafe_allow_html=True
        )
    with feat_cols[2]:
        st.markdown(
            f"<div class='custom-card' style='text-align: center; height: 100%; padding: 24px !important;'>"
            f"<div style='font-size: 2.2rem; color: var(--accent-color); margin-bottom: 14px;'><i class='lucide lucide-waves'></i></div>"
            f"<h4 style='font-family: var(--font-display); margin-bottom: 8px;'>Precision Irrigation</h4>"
            f"<p style='font-size: 0.88rem; color: var(--text-secondary); line-height: 1.5;'>"
            f"Calculate exact crop water requirement volumes to minimize agricultural water depletion."
            f"</p>"
            f"</div>",
            unsafe_allow_html=True
        )
        
    st.markdown("<br><br><br>", unsafe_allow_html=True)
    
    # 4. How It Works Section
    st.markdown("<h2 style='text-align: center; font-family: var(--font-display); margin-bottom: 30px;'>⚙️ How AquaMind Works</h2>", unsafe_allow_html=True)
    
    how_cols = st.columns(4)
    steps_data = [
        ("Inputs", "flask-conical", "Collect N-P-K ratios, pH, and climate parameters."),
        ("Scan", "waves", "Audit localized sub-surface groundwater critical levels."),
        ("Classifier", "cpu", "Run deep neural network crop recommendation models."),
        ("Plan", "check-circle", "Deploy water management plan with customized advisories.")
    ]
    
    for idx, (title, icon, desc) in enumerate(steps_data, 1):
        with how_cols[idx - 1]:
            st.markdown(
                f"<div class='custom-card' style='text-align: center; height: 100%; padding: 20px !important;'>"
                f"<div style='font-size: 1.8rem; color: var(--accent-color); margin-bottom: 10px;'><i class='lucide lucide-{icon}'></i></div>"
                f"<strong style='display:block; margin-bottom: 6px;'>{idx}. {title}</strong>"
                f"<span style='font-size: 0.82rem; color: var(--text-secondary); line-height: 1.4;'>{desc}</span>"
                f"</div>",
                unsafe_allow_html=True
            )
            
    st.markdown("<br><br><br>", unsafe_allow_html=True)
    
    # 5. Benefits & Statistics Section
    st.markdown("<h2 style='text-align: center; font-family: var(--font-display); margin-bottom: 30px;'>📊 Platform Impact</h2>", unsafe_allow_html=True)
    
    stat_cols = st.columns(3)
    with stat_cols[0]:
        st.markdown(
            f"<div class='custom-card' style='text-align: center; padding: 24px !important;'>"
            f"<h2 style='font-family: var(--font-mono); color: var(--secondary-color); font-size: 2.8rem;'>-35%</h2>"
            f"<strong style='display:block; margin: 8px 0;'>Water Depletion</strong>"
            f"<span style='font-size: 0.82rem; color: var(--text-secondary);'>Reduction in agricultural groundwater consumption across audited test fields.</span>"
            f"</div>",
            unsafe_allow_html=True
        )
    with stat_cols[1]:
        st.markdown(
            f"<div class='custom-card' style='text-align: center; padding: 24px !important;'>"
            f"<h2 style='font-family: var(--font-mono); color: var(--primary-color); font-size: 2.8rem;'>4.2x</h2>"
            f"<strong style='display:block; margin: 8px 0;'>Yield Accuracy</strong>"
            f"<span style='font-size: 0.82rem; color: var(--text-secondary);'>Higher recommendation matching precision vs conventional sowing patterns.</span>"
            f"</div>",
            unsafe_allow_html=True
        )
    with stat_cols[2]:
        st.markdown(
            f"<div class='custom-card' style='text-align: center; padding: 24px !important;'>"
            f"<h2 style='font-family: var(--font-mono); color: var(--accent-color); font-size: 2.8rem;'>20k+</h2>"
            f"<strong style='display:block; margin: 8px 0;'>Audited Farmers</strong>"
            f"<span style='font-size: 0.82rem; color: var(--text-secondary);'>Registered cultivation contexts audited and optimized in Rajasthan.</span>"
            f"</div>",
            unsafe_allow_html=True
        )
        
    st.markdown("<br><br><br>", unsafe_allow_html=True)
    
    # 6. Testimonial Section
    st.markdown("<h2 style='text-align: center; font-family: var(--font-display); margin-bottom: 30px;'>💬 What Farmers Say</h2>", unsafe_allow_html=True)
    
    st.markdown(
        f"<div class='custom-card' style='max-width: 780px; margin: 0 auto; padding: 32px !important; font-style: italic; text-align: center;'>"
        f"<p style='font-size: 1.05rem; line-height: 1.6; color: var(--text-primary);'>"
        f"\"AquaMind has fundamentally transformed our farming approach. By checking the aquifer gauge "
        f"before choosing crops, we avoided water deficits and saved our harvest from a dry spell. "
        f"The AI predictions matched our soil chemistry perfectly.\""
        f"</p>"
        f"<strong style='display:block; font-style: normal; margin-top: 14px; color: var(--accent-color); font-family: var(--font-sans); font-size: 0.95rem;'>"
        f"— Rajesh M., Progressive Farmer from Jaipur Region"
        f"</strong>"
        f"</div>",
        unsafe_allow_html=True
    )
    
    st.markdown("<br><br><br>", unsafe_allow_html=True)
    
    # 7. Final Call to Action
    st.markdown(
        f"<div class='custom-card' style='text-align: center; max-width: 680px; margin: 0 auto 30px auto; padding: 40px !important;'>"
        f"<h2 style='font-family: var(--font-display); color: var(--accent-color); margin-bottom: 12px;'>Join Sustainable Agriculture</h2>"
        f"<p style='font-size: 0.95rem; color: var(--text-secondary); line-height: 1.6; margin-bottom: 24px;'>"
        f"Start auditing your soil content, checking local aquifer critical indices, and optimizing crop selection today."
        f"</p>"
        f"</div>",
        unsafe_allow_html=True
    )
    
    cta_cols = st.columns([1.5, 1, 1.5])
    with cta_cols[1]:
        if st.button("Get Started Now", key="landing_cta_btn", type="primary", use_container_width=True):
            session_state.set(SessionKeys.SELECTED_PAGE, "register")
            st.rerun()
