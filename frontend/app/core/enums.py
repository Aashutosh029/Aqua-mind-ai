"""
Centralized Enumerations for AquaMind AI Frontend.
Maintains type definitions for roles, themes, environments, and response states.
"""
from enum import Enum


class UserRole(str, Enum):
    """User access capabilities (RBAC support)."""
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"


class ThemeMode(str, Enum):
    """UI presentation themes."""
    LIGHT = "light"
    DARK = "dark"


class StatusType(str, Enum):
    """Semantic notification levels and status categories."""
    SUCCESS = "success"
    WARNING = "warning"
    DANGER = "danger"
    INFO = "info"


class Environment(str, Enum):
    """Running target environments."""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class NotificationType(str, Enum):
    """Type of notification messages."""
    ALERT = "alert"
    BANNER = "banner"
    TOAST = "toast"
