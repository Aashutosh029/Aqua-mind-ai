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
    PREVIOUS_PAGE = "previous_page"
    NAV_STACK = "nav_stack"
    NAV_INDEX = "nav_index"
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
            SessionKeys.PREVIOUS_PAGE: "dashboard",
            SessionKeys.NAV_STACK: ["dashboard"],
            SessionKeys.NAV_INDEX: 0,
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

    @classmethod
    def get_previous_page(cls) -> str:
        """
        Retrieves stored previous workflow page, defaulting safely to 'dashboard'.
        """
        prev = cls.get(SessionKeys.PREVIOUS_PAGE, "dashboard")
        if not prev or prev in ("profile", "settings", "user_management"):
            return "dashboard"
        return prev

    @classmethod
    def set_previous_page(cls, page: str) -> None:
        """
        Stores the previous workflow page origin.
        Ignores profile/settings pages to prevent navigation loops.
        """
        if page and page not in ("profile", "settings", "user_management", "login", "register", "landing"):
            cls.set(SessionKeys.PREVIOUS_PAGE, page)

    @classmethod
    def navigate_to(cls, page: str) -> None:
        """
        Centralized page navigation dispatcher.
        Updates active route, syncs history stack, and triggers rerun.
        """
        if not page:
            return
        cls.set(SessionKeys.SELECTED_PAGE, page)
        cls.push_page(page)
        st.rerun()

    @classmethod
    def navigate_back(cls) -> None:
        """
        Returns the application state to the recorded previous workflow page.
        """
        target_page = cls.get_previous_page()
        cls.set(SessionKeys.SELECTED_PAGE, target_page)

    @classmethod
    def push_page(cls, page: str) -> None:
        """
        Pushes a new page to the navigation history stack.
        Clears forward history and avoids duplicate consecutive entries.
        """
        if not page or page in ("login", "register", "landing"):
            return
            
        stack = list(cls.get(SessionKeys.NAV_STACK, ["dashboard"]))
        index = cls.get(SessionKeys.NAV_INDEX, 0)
        
        if not stack:
            cls.set(SessionKeys.NAV_STACK, [page])
            cls.set(SessionKeys.NAV_INDEX, 0)
            return

        index = max(0, min(index, len(stack) - 1))
        
        if stack[index] == page:
            return

        stack = stack[:index + 1]
        stack.append(page)
        new_index = len(stack) - 1

        cls.set(SessionKeys.NAV_STACK, stack)
        cls.set(SessionKeys.NAV_INDEX, new_index)

    @classmethod
    def can_go_back(cls) -> bool:
        """Checks if previous page exists in navigation history."""
        index = cls.get(SessionKeys.NAV_INDEX, 0)
        return index > 0

    @classmethod
    def can_go_forward(cls) -> bool:
        """Checks if forward page exists in navigation history."""
        stack = cls.get(SessionKeys.NAV_STACK, ["dashboard"])
        index = cls.get(SessionKeys.NAV_INDEX, 0)
        return index < len(stack) - 1

    @classmethod
    def go_back(cls) -> Optional[str]:
        """Navigates back to the previous page in history."""
        if cls.can_go_back():
            index = cls.get(SessionKeys.NAV_INDEX, 0) - 1
            stack = cls.get(SessionKeys.NAV_STACK, ["dashboard"])
            target = stack[index]
            cls.set(SessionKeys.NAV_INDEX, index)
            cls.set(SessionKeys.SELECTED_PAGE, target)
            return target
        return None

    @classmethod
    def go_forward(cls) -> Optional[str]:
        """Navigates forward to the next page in history."""
        if cls.can_go_forward():
            index = cls.get(SessionKeys.NAV_INDEX, 0) + 1
            stack = cls.get(SessionKeys.NAV_STACK, ["dashboard"])
            target = stack[index]
            cls.set(SessionKeys.NAV_INDEX, index)
            cls.set(SessionKeys.SELECTED_PAGE, target)
            return target
        return None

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

