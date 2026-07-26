"""
Centralized Groundwater Category Utility for AquaMind AI.
Provides standardized AquaMind AI groundwater depth categories, scientific interpretation,
color scales, and HTML badge formatting across all frontend modules.
"""
from typing import Dict, Any

# AquaMind AI Centralized Groundwater Categories Mapping
GROUNDWATER_CATEGORIES = {
    "Healthy": {
        "label": "Healthy",
        "color": "#10b981",       # Emerald Green
        "bg_badge": "#065f46",
        "border_badge": "#059669",
        "text_badge": "#34d399",
        "description": "Groundwater remains relatively shallow with no significant long-term decline."
    },
    "Moderate": {
        "label": "Moderate",
        "color": "#f59e0b",       # Amber Yellow
        "bg_badge": "#78350f",
        "border_badge": "#d97706",
        "text_badge": "#fbbf24",
        "description": "Water table is at moderate depth; extraction requires active monitoring."
    },
    "Deep": {
        "label": "Deep",
        "color": "#f97316",       # Orange
        "bg_badge": "#7c2d12",
        "border_badge": "#ea580c",
        "text_badge": "#fdba74",
        "description": "Water table exhibits elevated depletion; water conservation measures recommended."
    },
    "Very Deep": {
        "label": "Very Deep",
        "color": "#ef4444",       # Vibrant Red
        "bg_badge": "#7f1d1d",
        "border_badge": "#dc2626",
        "text_badge": "#fca5a5",
        "description": "Severe groundwater deficit detected; urgent artificial recharge and crop switching required."
    }
}

# Legacy Term Mapping Table
_LEGACY_MAP = {
    "safe": "Healthy",
    "healthy": "Healthy",
    "semi-critical": "Moderate",
    "semi critical": "Moderate",
    "moderate": "Moderate",
    "critical": "Deep",
    "deep": "Deep",
    "over-exploited": "Very Deep",
    "over exploited": "Very Deep",
    "very deep": "Very Deep",
    "very-deep": "Very Deep"
}


def normalize_groundwater_category(raw_status: str, depth_meters: float = None) -> str:
    """
    Normalizes any status string or numeric depth to one of the 4 standard AquaMind AI Categories:
    - Healthy
    - Moderate
    - Deep
    - Very Deep
    """
    if raw_status:
        clean = str(raw_status).strip().lower()
        if clean in _LEGACY_MAP:
            return _LEGACY_MAP[clean]
            
    # Numeric depth fallback if status is missing or unrecognized
    if depth_meters is not None:
        if depth_meters < 15.0:
            return "Healthy"
        elif depth_meters < 30.0:
            return "Moderate"
        elif depth_meters < 45.0:
            return "Deep"
        else:
            return "Very Deep"
            
    return "Healthy"


def get_groundwater_color(raw_status: str, depth_meters: float = None) -> str:
    """
    Returns the standardized hex color for a given status or depth.
    """
    cat = normalize_groundwater_category(raw_status, depth_meters)
    return GROUNDWATER_CATEGORIES.get(cat, GROUNDWATER_CATEGORIES["Healthy"])["color"]


def get_groundwater_badge_style(raw_status: str, depth_meters: float = None) -> Dict[str, str]:
    """
    Returns the badge style properties for rendering UI badges.
    """
    cat = normalize_groundwater_category(raw_status, depth_meters)
    return GROUNDWATER_CATEGORIES.get(cat, GROUNDWATER_CATEGORIES["Healthy"])


def get_groundwater_interpretation(raw_status: str, depth_meters: float = None) -> str:
    """
    Returns scientific assessment interpretation statement for a given aquifer condition (ISSUE 3).
    """
    cat = normalize_groundwater_category(raw_status, depth_meters)
    return GROUNDWATER_CATEGORIES.get(cat, GROUNDWATER_CATEGORIES["Healthy"])["description"]
