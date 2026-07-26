"""
Login Page View for AquaMind AI Frontend.
Renders split layout login form, handles validators, triggers session authentication.
"""

import time
import streamlit as st
from app.auth import auth_manager
from app.auth.auth_guard import guard_guest_page
from app.components.feedback.alerts import render_success_alert
from app.components.feedback.errors import render_error_state
from app.components.layout.page_template import render_base_page
from app.state.session_state import SessionKeys, session_state


def render_page() -> None:
    """
    Renders the login layout screen with split design.
    """
    # 1. Enforce guest status
    guard_guest_page()

    # Initialize forgot password state if not present
    if "forgot_password_step" not in st.session_state:
        st.session_state.forgot_password_step = None

    token = session_state.auth_token or ""

    # Inject Centered Auth CSS
    st.markdown(
        """
    <style>
    div[data-testid="stHorizontalBlock"]:has(.auth-marker) > div[data-testid="column"]:nth-of-type(2) {
        background-color: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: var(--radius-lg);
        padding: 40px;
        box-shadow: var(--box-shadow-md);
        margin-top: 8vh;
        margin-bottom: 8vh;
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
    """,
        unsafe_allow_html=True,
    )

    # Centered Layout
    spacer_left, main_col, spacer_right = st.columns([1, 1.4, 1])

    with main_col:
        st.markdown("<div class='auth-marker'></div>", unsafe_allow_html=True)

        # Branding Header
        st.markdown(
            f"<div class='text-center mb-lg'>"
            f"<h2 class='display-title'>AquaMind AI</h2>"
            f"<p class='text-secondary mb-0' style='font-size: 0.95rem;'>Smarter decision support for sustainable agriculture.</p>"
            f"</div>",
            unsafe_allow_html=True,
        )
        # Check if user is in forgot password flow
        fps = st.session_state.forgot_password_step

        if fps == 1:
            # Step 1: Input Email
            st.markdown(
                "<h3 class='section-title'>🔑 Forgot Password</h3>",
                unsafe_allow_html=True,
            )
            st.progress(0.33, text="Step 1 of 3: Request Verification Code")
            st.markdown(
                "<p class='section-subtitle mb-md'>Enter your email address to receive a verification reset code.</p>",
                unsafe_allow_html=True,
            )

            from app.components.auth.form_fields import render_email_field

            reset_email = render_email_field(
                label="Email Address", key="reset_email_input"
            )

            st.markdown("<div class='mb-md'></div>", unsafe_allow_html=True)
            if st.button(
                "Send Verification Code",
                type="primary",
                use_container_width=True,
            ):
                if reset_email:
                    with st.spinner("Requesting verification code..."):
                        try:
                            st.session_state.reset_password_email = reset_email
                            success = auth_manager.forgot_password(reset_email)
                            if success:
                                st.success("Verification code sent successfully!")
                                time.sleep(1.0)
                                st.session_state.forgot_password_step = 2
                                st.rerun()
                        except Exception as e:
                            render_error_state(
                                error=e,
                                title="Request Failed",
                                user_message="Unable to send verification email. Please try again.",
                            )
                else:
                    st.error("Please enter a valid email address.")

            if st.button("Back to Login", key="reset_back_login_btn"):
                st.session_state.forgot_password_step = None
                st.rerun()

        elif fps == 2:
            # Step 2: Verification Code
            st.markdown(
                "<h3 class='section-title'>🛡️ Email Verification</h3>",
                unsafe_allow_html=True,
            )
            st.progress(0.66, text="Step 2 of 3: Enter Verification Code")
            st.markdown(
                "<p class='section-subtitle mb-md'>Enter the 6-digit code sent to your email.</p>",
                unsafe_allow_html=True,
            )

            v_code = st.text_input(
                "Verification Code", max_chars=6, key="v_code_input"
            )

            st.markdown("<div class='mb-md'></div>", unsafe_allow_html=True)
            if st.button(
                "Verify Code", type="primary", use_container_width=True
            ):
                if len(v_code) == 6:
                    with st.spinner("Verifying code..."):
                        try:
                            email = st.session_state.get("reset_password_email")
                            success = auth_manager.verify_otp(email, v_code)
                            if success:
                                st.session_state.reset_password_otp = v_code
                                st.success("Code verified successfully!")
                                time.sleep(1.0)
                                st.session_state.forgot_password_step = 3
                                st.rerun()
                        except Exception as e:
                            render_error_state(
                                error=e,
                                title="Verification Failed",
                                user_message="Invalid or expired verification code.",
                            )
                else:
                    st.error("Please enter the 6-digit code.")

            if st.button("Back", key="reset_back_step2_btn"):
                st.session_state.forgot_password_step = 1
                st.rerun()

        elif fps == 3:
            # Step 3: Reset Password
            st.markdown(
                "<h3 class='section-title'>🔄 Reset Password</h3>",
                unsafe_allow_html=True,
            )
            st.progress(1.0, text="Step 3 of 3: Establish New Password")
            st.markdown(
                "<p class='section-subtitle mb-md'>Enter your new account password.</p>",
                unsafe_allow_html=True,
            )

            from app.components.auth.form_fields import render_password_field

            new_pwd = render_password_field(
                label="Password", key="new_pwd_input"
            )
            confirm_pwd = st.text_input(
                "Confirm Password", type="password", key="confirm_pwd_input"
            )

            st.markdown("<div class='mb-md'></div>", unsafe_allow_html=True)
            if st.button(
                "Reset Password", type="primary", use_container_width=True
            ):
                from app.utils.validators import validate_password_strength

                pwd_valid, pwd_err = validate_password_strength(new_pwd)

                if pwd_valid and new_pwd == confirm_pwd:
                    with st.spinner("Resetting password..."):
                        try:
                            email = st.session_state.get("reset_password_email")
                            otp = st.session_state.get("reset_password_otp")
                            success = auth_manager.reset_password(
                                email, otp, new_pwd
                            )
                            if success:
                                st.success(
                                    "Password reset successfully! Redirecting to login..."
                                )
                                time.sleep(1.5)
                                st.session_state.forgot_password_step = None
                                st.session_state.pop(
                                    "reset_password_email", None
                                )
                                st.session_state.pop(
                                    "reset_password_otp", None
                                )
                                st.rerun()
                        except Exception as e:
                            render_error_state(
                                error=e,
                                title="Reset Failed",
                                user_message="Failed to reset password. Please try again.",
                            )
                elif new_pwd != confirm_pwd:
                    st.error("Passwords do not match.")
                else:
                    st.error(pwd_err)

        else:
            # Standard Login Form
            st.markdown(
                f"<div class='mb-lg'>"
                f"<h2 class='section-title'>Welcome Back</h2>"
                f"<div class='section-subtitle'>Enter credentials to access decision analytics.</div>"
                f"</div>",
                unsafe_allow_html=True,
            )

            from app.components.auth.form_fields import (
                render_email_field,
                render_password_field,
                render_remember_me,
            )

            with st.form("aquamind_login_split_form"):
                email = render_email_field(
                    label="Email Address", key="login_email_input"
                )
                password = render_password_field(
                    label="Password", key="login_password_input"
                )
                remember_me = render_remember_me(
                    label="Remember Me",
                    default=False,
                    key="login_remember_checkbox",
                )

                submitted = st.form_submit_button(
                    "Sign In", use_container_width=True
                )

            if submitted:
                if email and password:
                    with st.spinner("Authenticating credentials..."):
                        try:
                            time.sleep(0.5)
                            success = auth_manager.login(
                                email=email,
                                password=password,
                                remember_me=remember_me,
                            )
                            if success:
                                render_success_alert(
                                    "Login successful! Redirecting..."
                                )
                                time.sleep(1.0)
                                session_state.set(
                                    SessionKeys.SELECTED_PAGE, "dashboard"
                                )
                                st.rerun()
                        except Exception as e:
                            render_error_state(
                                error=e,
                                title="Sign In Failed",
                                user_message="Invalid credentials. Please verify your email or password and try again.",
                            )
                else:
                    st.error("Please enter email and password.")

            # Quick navigation links (Forgot Password & Create Account)
            st.markdown("<div class='mb-md'></div>", unsafe_allow_html=True)

            col_links = st.columns([1, 1])
            with col_links[0]:
                if st.button("Forgot Password?", key="login_forgot_pwd_btn"):
                    st.session_state.forgot_password_step = 1
                    st.rerun()
            with col_links[1]:
                if st.button(
                    "Create Account",
                    key="login_to_register_nav_btn",
                    use_container_width=True,
                ):
                    session_state.set(SessionKeys.SELECTED_PAGE, "register")
                    st.rerun()
