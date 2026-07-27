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
    # 1. Full-Screen Hero Section (Official Approved Rajasthan Cinematic Hero Banner)
    from app.components.layout.image_system import get_image_b64
    hero_b64 = get_image_b64("landing page.png")
    
    bg_style = f"background: url('data:image/png;base64,{hero_b64}') center center / cover no-repeat;" if hero_b64 else "background: #0f172a;"
    
    hero_html = (
        f'<div class="landing-hero-fullscreen" style="position: relative; width: 100%; min-height: 72vh; border-radius: var(--radius-lg, 20px); overflow: hidden; margin-bottom: 40px; {bg_style} border: 1px solid var(--border-color); box-shadow: 0 12px 40px rgba(0, 0, 0, 0.2); display: flex; align-items: center; padding: 56px 44px;">'
        f'<div style="position: absolute; top: 0; left: 0; bottom: 0; width: 65%; background: linear-gradient(90deg, rgba(15, 23, 42, 0.65) 0%, rgba(15, 23, 42, 0.35) 60%, rgba(15, 23, 42, 0) 100%); z-index: 1; pointer-events: none;"></div>'
        f'<div style="max-width: 600px; z-index: 2; position: relative;">'
        f'<span class="status-badge" style="background: rgba(16, 185, 129, 0.25) !important; color: #ffffff !important; border: 1px solid rgba(52, 211, 153, 0.5) !important; padding: 6px 14px !important; border-radius: 9999px !important; font-size: 0.82rem !important; font-weight: 700 !important; letter-spacing: 1px !important; display: inline-block !important; margin-bottom: 18px !important; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2) !important;">AQUAMIND AI PLATFORM</span>'
        f'<h1 style="font-family: var(--font-display) !important; font-size: 3.2rem !important; font-weight: 800 !important; margin-bottom: 18px !important; line-height: 1.18 !important; color: #ffffff !important; text-shadow: 0 2px 10px rgba(0, 0, 0, 0.75), 0 4px 20px rgba(0, 0, 0, 0.5) !important;">AI-Powered Water Intelligence</h1>'
        f'<p style="color: #e2e8f0 !important; font-family: var(--font-sans) !important; font-size: 1.2rem !important; line-height: 1.6 !important; margin-bottom: 0 !important; text-shadow: 0 2px 8px rgba(0, 0, 0, 0.75) !important;">Helping Rajasthan farmers make smarter irrigation and crop decisions.</p>'
        f'</div>'
        f'</div>'
    )
    st.markdown(hero_html, unsafe_allow_html=True)
    
    # 2. Hero Action Button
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
            
    st.markdown("<br><br>", unsafe_allow_html=True)
    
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
