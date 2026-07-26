"""
Authentication Page Guard and Redirect Helpers for AquaMind AI Frontend.
Restricts routes access based on authentication status and user permissions.
"""
import streamlit as st
from app.state.session_state import session_state, SessionKeys
from app.core.permissions import check_permission
from app.core.enums import UserRole


def guard_authenticated_page() -> None:
    """
    Protects pages intended only for logged-in users.
    Redirects guests to the login page.
    """
    if not session_state.is_authenticated:
        # Redirect guest to login
        session_state.set(SessionKeys.SELECTED_PAGE, "login")
        st.rerun()


def guard_guest_page() -> None:
    """
    Protects views intended only for guests (e.g. login/registration pages).
    Redirects authenticated users to the home dashboard view.
    """
    if session_state.is_authenticated:
        # Redirect authenticated user to home dashboard
        session_state.set(SessionKeys.SELECTED_PAGE, "home")
        st.rerun()


def guard_permission(required_permission: str) -> bool:
    """
    Enforces role permissions checks for administrative or sensitive views.
    
    Args:
        required_permission: Permission key string.
        
    Returns:
        bool: True if user role is authorized.
    """
    user_info = session_state.current_user
    if not user_info:
        return False
        
    user_role = UserRole(user_info.get("role", UserRole.GUEST.value))
    return check_permission(user_role, required_permission)
