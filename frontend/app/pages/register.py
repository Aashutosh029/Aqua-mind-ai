"""
Registration Page View for AquaMind AI Frontend.
Renders split layout onboarding registration wizard.
"""
import streamlit as st
import time
import base64
import os
from app.auth.auth_guard import guard_guest_page
from app.auth import auth_manager
from app.components.layout.page_template import render_base_page
from app.components.feedback.alerts import render_success_alert
from app.components.feedback.errors import render_error_state
from app.state.session_state import session_state, SessionKeys


def render_page() -> None:
    """
    Renders the sign up layout screen with onboarding stepper.
    """
    # 1. Enforce guest status
    guard_guest_page()

    # Initialize onboarding step state if not present
    if "signup_step" not in st.session_state:
        st.session_state.signup_step = 1
        st.session_state.signup_name = ""
        st.session_state.signup_email = ""
        st.session_state.signup_password = ""
        st.session_state.signup_role = "Farmer"

    step = st.session_state.signup_step

    # Inject Centered Auth CSS
    st.markdown("""
    <style>
    div[data-testid="stHorizontalBlock"]:has(.auth-marker) > div[data-testid="column"]:nth-of-type(2) {
        background-color: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: var(--radius-lg);
        padding: 40px;
        box-shadow: var(--box-shadow-md);
        margin-top: 5vh;
        margin-bottom: 5vh;
    }
    @media (max-width: 768px) {
        div[data-testid="stHorizontalBlock"]:has(.auth-marker) > div[data-testid="column"]:nth-of-type(2) {
            padding: 20px;
            margin-top: 2vh;
            background-color: transparent;
            border: none;
            box-shadow: none;
        }
    }
    </style>
    """, unsafe_allow_html=True)

    # Centered Layout
    spacer_left, main_col, spacer_right = st.columns([1, 1.4, 1])

    with main_col:
        st.markdown("<div class='auth-marker'></div>", unsafe_allow_html=True)
        
        # Branding Header
        st.markdown(
            f"<div class='text-center mb-lg'>"
            f"<h2 class='display-title'>AquaMind AI</h2>"
            f"<p class='text-secondary mb-0' style='font-size: 0.95rem;'>Join the community for sustainable agriculture insights.</p>"
            f"</div>",
            unsafe_allow_html=True
        )

        st.markdown(
            f"<div class='mb-md'>"
            f"<h2 class='section-title'>Onboarding Registration</h2>"
            f"</div>",
            unsafe_allow_html=True
        )
        st.progress(step / 4.0, text=f"Step {step} of 4")

        # Render Onboarding Steps
        if step == 1:
            st.markdown("#### Name Details")
            st.markdown("<p class='text-secondary mb-sm' style='font-size: 0.85rem;'>Enter your full display name to profile your account.</p>", unsafe_allow_html=True)
            name_val = st.text_input("Full Name *", value=st.session_state.signup_name, placeholder="Rajesh Kumar")
            st.session_state.signup_name = name_val

        elif step == 2:
            st.markdown("#### Contact Email Address")
            st.markdown("<p class='text-secondary mb-sm' style='font-size: 0.85rem;'>We use this email to synchronize data contexts and send audits.</p>", unsafe_allow_html=True)
            from app.components.auth.form_fields import render_email_field
            email_val = render_email_field(label="Email Address", key="register_email_step_input")
            # Cache the value
            st.session_state.signup_email = email_val

        elif step == 3:
            st.markdown("#### Security Credentials")
            st.markdown("<p class='text-secondary mb-sm' style='font-size: 0.85rem;'>Establish a strong account password (at least 8 characters).</p>", unsafe_allow_html=True)
            from app.components.auth.form_fields import render_password_field
            pass_val = render_password_field(label="Password", key="register_password_step_input")
            st.session_state.signup_password = pass_val

        elif step == 4:
            st.markdown("#### Select Platform Role")
            st.markdown("<p class='text-secondary mb-sm' style='font-size: 0.85rem;'>Customize dashboard features based on your profession.</p>", unsafe_allow_html=True)
            role_val = st.selectbox(
                "Onboarding Role *",
                options=["Farmer", "Researcher", "Government", "Student"],
                index=["Farmer", "Researcher", "Government", "Student"].index(st.session_state.signup_role)
            )
            st.session_state.signup_role = role_val

        # Stepper Form Navigation
        st.markdown("<div class='mb-xl'></div>", unsafe_allow_html=True)
        nav_cols = st.columns([1, 1])

        with nav_cols[0]:
            if step > 1:
                if st.button("← Back", key="onboard_back_btn", use_container_width=True):
                    st.session_state.signup_step = step - 1
                    st.rerun()
            else:
                if st.button("Cancel", key="onboard_cancel_btn", use_container_width=True):
                    session_state.set(SessionKeys.SELECTED_PAGE, "landing")
                    st.rerun()

        with nav_cols[1]:
            if step < 4:
                if st.button("Next Step →", key="onboard_next_btn", use_container_width=True):
                    # Validation before advancing
                    if step == 1 and not st.session_state.signup_name.strip():
                        st.error("Name field is required.")
                    elif step == 2:
                        from app.utils.validators import validate_email
                        valid, err = validate_email(st.session_state.signup_email)
                        if not valid:
                            st.error(err)
                        else:
                            st.session_state.signup_step = step + 1
                            st.rerun()
                    elif step == 3:
                        from app.utils.validators import validate_password_strength
                        valid, err = validate_password_strength(st.session_state.signup_password)
                        if not valid:
                            st.error(err)
                        else:
                            st.session_state.signup_step = step + 1
                            st.rerun()
                    else:
                        st.session_state.signup_step = step + 1
                        st.rerun()
            else:
                if st.button("Complete Sign Up 🏁", key="onboard_submit_btn", type="primary", use_container_width=True):
                    name = st.session_state.signup_name
                    email = st.session_state.signup_email
                    password = st.session_state.signup_password
                    
                    with st.spinner("Submitting registration details..."):
                        try:
                            time.sleep(0.5)
                            success = auth_manager.register(
                                name=name,
                                email=email,
                                password=password
                            )
                            if success:
                                render_success_alert("Registration successful! Redirecting to login...")
                                time.sleep(1.2)
                                
                                # Clear states
                                st.session_state.signup_step = 1
                                st.session_state.signup_name = ""
                                st.session_state.signup_email = ""
                                st.session_state.signup_password = ""
                                
                                session_state.set(SessionKeys.SELECTED_PAGE, "login")
                                st.rerun()
                        except Exception as e:
                            render_error_state(
                                error=e,
                                title="Registration Failed",
                                user_message="An account already exists with this email, or there was a connection error."
                            )
