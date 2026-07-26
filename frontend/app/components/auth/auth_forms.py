"""
Reusable Authentication Form components for Login and Register pages.
Encapsulates form widgets, validation checking, and submission button handlers.
"""
import streamlit as st
from typing import Tuple, Optional
from app.components.auth.form_fields import (
    render_email_field, render_password_field, render_remember_me
)
from app.utils.validators import validate_email, validate_password_strength


def render_login_form() -> Optional[Tuple[str, str, bool]]:
    """
    Renders login input fields and handles input validation on submission.
    
    Returns:
        Optional[Tuple[str, str, bool]]: Tuple of (email, password, remember_me) if form submitted successfully.
    """
    st.markdown("<h3 style='text-align: center; margin-top: 0px;'>Login to AquaMind</h3>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: var(--text-secondary); margin-bottom: 24px;'>Enter credentials to access decision analytics.</p>", unsafe_allow_html=True)
    
    with st.form("aquamind_login_form"):
        email = render_email_field(key="login_email_input")
        password = render_password_field(key="login_password_input")
        remember_me = render_remember_me(key="login_remember_checkbox")
        
        submitted = st.form_submit_button("Sign In", use_container_width=True)
        
        if submitted:
            # Validate input properties
            email_valid, email_err = validate_email(email)
            if not email_valid:
                st.error(email_err)
                return None
                
            if not password:
                st.error("Password is required.")
                return None
                
            return email.strip(), password, remember_me
            
    return None


def render_register_form() -> Optional[Tuple[str, str, str]]:
    """
    Renders registration input fields and handles checks for complexity and password confirmations.
    
    Returns:
        Optional[Tuple[str, str, str]]: Tuple of (name, email, password) if form submitted successfully.
    """
    st.markdown("<h3 style='text-align: center; margin-top: 0px;'>Create User Account</h3>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: var(--text-secondary); margin-bottom: 24px;'>Sign up to request crop predictions and water forecasts.</p>", unsafe_allow_html=True)
    
    with st.form("aquamind_register_form"):
        name = st.text_input("Full Name", placeholder="enter your name...", key="register_name_input")
        email = render_email_field(key="register_email_input")
        password = render_password_field(label="Password (min 8 chars, 1 uppercase, 1 number)", key="register_password_input")
        confirm_password = st.text_input("Confirm Password", placeholder="confirm password...", type="password", key="register_confirm_password_input")
        
        submitted = st.form_submit_button("Create Account", use_container_width=True)
        
        if submitted:
            # 1. Validate name
            if not name or len(name.strip()) < 2:
                st.error("Please enter a valid full name (minimum 2 characters).")
                return None
                
            # 2. Validate email
            email_valid, email_err = validate_email(email)
            if not email_valid:
                st.error(email_err)
                return None
                
            # 3. Validate password strength
            pwd_valid, pwd_err = validate_password_strength(password)
            if not pwd_valid:
                st.error(pwd_err)
                return None
                
            # 4. Check password confirmation matches
            if password != confirm_password:
                st.error("Passwords do not match. Please verify your entries.")
                return None
                
            return name.strip(), email.strip(), password
            
    return None
