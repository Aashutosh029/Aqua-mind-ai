"""
Session State Management for AquaMind AI Frontend.
Provides typed accessors, safety guards, initialization routines, and complete workflow reset handlers.
Defensively aliased accessors prevent AttributeError runtime exceptions across all pages.
"""

from typing import Any, Dict, Optional
import streamlit as st
from app.utils.errors import SessionStateError


class SessionKeys:
    """
    Keys used as index in streamlit's st.session_state dictionary.
    Guarantees consistency and prevents typos across different pages/components.
    """

    AUTH_TOKEN = "auth_token"
    CURRENT_USER = "current_user"
    SELECTED_PAGE = "selected_page"
    SELECTED_DISTRICT_ID = "selected_district_id"
    THEME_MODE = "theme_mode"
    PREDICTION_INPUTS = "prediction_inputs"
    PREDICTION_RESULTS = "prediction_results"


class SessionStateManager:
    """
    Manager offering typed and safe read/write accessors to st.session_state keys.
    """

    @staticmethod
    def initialize() -> None:
        """
        Initializes default values for session keys if not already present.
        """
        defaults = {
            SessionKeys.AUTH_TOKEN: None,
            SessionKeys.CURRENT_USER: None,
            SessionKeys.SELECTED_PAGE: "landing",
            SessionKeys.SELECTED_DISTRICT_ID: None,
            SessionKeys.THEME_MODE: "light",
            SessionKeys.PREDICTION_INPUTS: {},
            SessionKeys.PREDICTION_RESULTS: None,
        }
        for key, val in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = val

    @classmethod
    def get(cls, key: str, default: Any = None) -> Any:
        """
        Safely retrieves a value from session state without raising AttributeError or KeyError.
        """
        return st.session_state.get(key, default)

    @classmethod
    def set(cls, key: str, value: Any) -> None:
        """
        Safely updates a value in session state.
        """
        st.session_state[key] = value

    @classmethod
    def reset(cls) -> None:
        """
        Resets session state to default initialized values.
        """
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        cls.initialize()

    @classmethod
    def reset_assessment_workflow(cls) -> None:
        """
        Completely clears and resets all active assessment data, crop recommendations,
        AI explanations, hydro-geological overrides, soil parameters, wizard steps,
        and temporary session objects. Returns application state to a clean Dashboard.
        Preserves active authentication tokens and user preferences.
        """
        preserved_keys = {
            SessionKeys.AUTH_TOKEN: st.session_state.get(SessionKeys.AUTH_TOKEN),
            SessionKeys.CURRENT_USER: st.session_state.get(
                SessionKeys.CURRENT_USER
            ),
            SessionKeys.THEME_MODE: st.session_state.get(
                SessionKeys.THEME_MODE, "light"
            ),
        }

        # Clear ALL session state keys
        for key in list(st.session_state.keys()):
            del st.session_state[key]

        # Re-initialize session defaults
        cls.initialize()

        # Restore preserved auth/theme settings
        for key, val in preserved_keys.items():
            if val is not None:
                st.session_state[key] = val

        # Reset navigation to Dashboard
        st.session_state[SessionKeys.SELECTED_PAGE] = "dashboard"

    # Typed Properties for Authentication
    @property
    def auth_token(self) -> Optional[str]:
        return self.get(SessionKeys.AUTH_TOKEN)

    @auth_token.setter
    def auth_token(self, token: Optional[str]) -> None:
        self.set(SessionKeys.AUTH_TOKEN, token)

    @property
    def current_user(self) -> Optional[Dict[str, Any]]:
        return self.get(SessionKeys.CURRENT_USER)

    @current_user.setter
    def current_user(self, user_info: Optional[Dict[str, Any]]) -> None:
        self.set(SessionKeys.CURRENT_USER, user_info)

    @property
    def user(self) -> Optional[Dict[str, Any]]:
        """Defensive property alias mapping session_state.user -> session_state.current_user."""
        return self.current_user

    @property
    def is_authenticated(self) -> bool:
        """Helper checking if active bearer token exists."""
        return self.auth_token is not None


# Instance of session manager for property accesses
session_state = SessionStateManager()
