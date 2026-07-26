"""
Reusable Form Field Widgets for Authentication.
Provides standard widgets for email input, secure password input, and checkbox toggles.
"""
import streamlit as st
from typing import Optional


def render_email_field(
    label: str = "Email Address",
    placeholder: str = "enter your email address...",
    key: Optional[str] = None
) -> str:
    """
    Renders a text input styled for email entries with a required indicator.
    """
    return st.text_input(
        label=f"{label} *",
        placeholder=placeholder,
        key=key,
        autocomplete="email"
    )


def render_password_field(
    label: str = "Password",
    placeholder: str = "enter password...",
    key: Optional[str] = None
) -> str:
    """
    Renders a text input with password masking/hiding using Streamlit's built-in password field.
    """
    return st.text_input(
        label=f"{label} *",
        placeholder=placeholder,
        type="password",
        key=key,
        autocomplete="current-password"
    )


def render_remember_me(
    label: str = "Remember session on this device",
    default: bool = False,
    key: Optional[str] = None
) -> bool:
    """
    Renders a standard checkbox to save token credentials in persistent storage.
    
    Args:
        label: Checkbox description.
        default: Initial value.
        key: Unique component key.
        
    Returns:
        bool: Checkbox checked state.
    """
    return st.checkbox(
        label=label,
        value=default,
        key=key
    )
