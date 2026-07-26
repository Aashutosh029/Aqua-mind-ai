"""
Role-Based Access Control (RBAC) Permission Definitions for AquaMind AI.
Registers system permissions and grants mappings by user roles.
"""
from typing import Set, Dict
from app.core.enums import UserRole


# System Permissions List
class Permissions:
    VIEW_ANALYTICS = "analytics:view"
    REQUEST_RECOMMENDATIONS = "recommendation:request"
    GENERATE_REPORTS = "reports:generate"
    MANAGE_USERS = "users:manage"
    MANAGE_SETTINGS = "settings:manage"


# RBAC Role-to-Permission Grants Map
ROLE_PERMISSIONS: Dict[UserRole, Set[str]] = {
    UserRole.GUEST: {
        Permissions.VIEW_ANALYTICS
    },
    UserRole.USER: {
        Permissions.VIEW_ANALYTICS,
        Permissions.REQUEST_RECOMMENDATIONS,
        Permissions.GENERATE_REPORTS
    },
    UserRole.ADMIN: {
        Permissions.VIEW_ANALYTICS,
        Permissions.REQUEST_RECOMMENDATIONS,
        Permissions.GENERATE_REPORTS,
        Permissions.MANAGE_USERS,
        Permissions.MANAGE_SETTINGS
    }
}


def check_permission(user_role: UserRole, permission: str) -> bool:
    """
    Checks if a given user role possesses the required permission.
    
    Args:
        user_role: The role type of the user.
        permission: The permission string key to inspect.
        
    Returns:
        bool: True if allowed, False otherwise.
    """
    if not user_role:
        return False
        
    grants = ROLE_PERMISSIONS.get(user_role, set())
    return permission in grants
