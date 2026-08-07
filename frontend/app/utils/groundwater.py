"""
Centralized Groundwater Category Utility for AquaMind AI.
Provides standardized AquaMind AI groundwater depth categories, scientific interpretation,
color scales, and HTML badge formatting across all frontend modules.
"""
from typing import Dict, Any, Optional
from branca.colormap import LinearColormap

# Professional Hydrogeological 8-Stop Continuous Color Scale (Phases 4 & 9)
# 0m (#08306b) -> 10m (#2171b5) -> 20m (#6baed6) -> 30m (#c6dbef) -> 40m (#fee08b) -> 50m (#fdae61) -> 60m (#f46d43) -> 70m+ (#a50026)
DEPTH_COLORMAP = LinearColormap(
    colors=[
        "#08306b",  # 0m   (Dark Blue)
        "#2171b5",  # 10m  (Medium Blue)
        "#6baed6",  # 20m  (Light Blue)
        "#c6dbef",  # 30m  (Ice Blue)
        "#fee08b",  # 40m  (Soft Yellow)
        "#fdae61",  # 50m  (Orange)
        "#f46d43",  # 60m  (Red-Orange)
        "#a50026",  # 70m+ (Dark Red)
    ],
    index=[0, 10, 20, 30, 40, 50, 60, 70],
    vmin=0,
    vmax=70,
    caption="Groundwater Depth (m bgl)"
)

def get_station_depth_color(depth_meters: float) -> str:
    """
    Returns exact hex color from continuous LinearColormap for groundwater monitoring stations.
    """
    val = max(0.0, float(depth_meters if depth_meters is not None else 15.0))
    val = min(70.0, val)
    return DEPTH_COLORMAP.rgb_hex_str(val)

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
    Normalizes any status string or numeric depth to one of the 4 standard AquaMind AI Categories
    using backend SSOT thresholds (12.0m, 20.0m, 28.0m):
    - Healthy: <= 12.0m bgl
    - Moderate: 12.0m - 20.0m bgl
    - Deep: 20.0m - 28.0m bgl
    - Very Deep: > 28.0m bgl
    """
    if raw_status:
        clean = str(raw_status).strip().lower()
        if clean in _LEGACY_MAP:
            return _LEGACY_MAP[clean]
            
    # Numeric depth fallback using backend SSOT thresholds (GroundwaterThresholds)
    if depth_meters is not None:
        abs_depth = abs(depth_meters)
        if abs_depth > 28.0:
            return "Very Deep"
        elif abs_depth > 20.0:
            return "Deep"
        elif abs_depth > 12.0:
            return "Moderate"
        else:
            return "Healthy"
            
    return "Healthy"


def get_scientific_groundwater_color(depth_meters: float = None, raw_status: str = None, view_mode: str = "depth") -> str:
    """
    Computes professional GIS color for district polygon rendering based on depth (m bgl) or RDSE risk classification.
    
    CGWB / NRSC Depth Color Scale (view_mode="depth"):
    - 0 – 5 m:    Dark Blue (#00429d)
    - 5 – 10 m:   Light Blue (#4791c5)
    - 10 – 15 m:  Yellow (#ffeb59)
    - 15 – 20 m:  Orange (#ff9e3b)
    - 20 – 40 m:  Red (#e83f25)
    - > 40 m:     Dark Red (#990000)

    RDSE 7-Level Risk Classification (view_mode="risk"):
    - Healthy (0-8m):         Blue (#1d4ed8)
    - Safe (8-15m):            Green (#10b981)
    - Moderate (15-22m):       Yellow (#facc15)
    - Semi-Critical (22-30m):  Orange (#fb923c)
    - Critical (30-40m):       Red (#ef4444)
    - Over-Exploited (40-55m): Crimson (#dc2626)
    - Extreme Stress (>55m):   Purple (#7e22ce)
    """
    if depth_meters is None:
        cat = normalize_groundwater_category(raw_status)
        default_depths = {"Healthy": 4.0, "Moderate": 12.0, "Deep": 25.0, "Very Deep": 50.0}
        depth_meters = default_depths.get(cat, 18.0)

    depth = max(0.0, float(abs(depth_meters)))

    if str(view_mode).lower() == "risk":
        if depth <= 8.0:
            return "#1d4ed8"  # 🔵 Healthy
        elif depth <= 15.0:
            return "#10b981"  # 🟢 Safe
        elif depth <= 22.0:
            return "#facc15"  # 🟡 Moderate
        elif depth <= 30.0:
            return "#fb923c"  # 🟠 Semi-Critical
        elif depth <= 40.0:
            return "#ef4444"  # 🔴 Critical
        elif depth <= 55.0:
            return "#dc2626"  # 🟥 Over-Exploited
        else:
            return "#7e22ce"  # 🟣 Extreme Stress

    # Continuous Hydrogeological Gradient (CGWB/NRSC Specification)
    stops = [
        (0.0,   (0, 66, 157)),     # #00429d Dark Blue (0m)
        (5.0,   (71, 145, 197)),   # #4791c5 Light Blue (5m)
        (10.0,  (115, 182, 230)),  # Light Sky Blue (10m)
        (15.0,  (255, 235, 89)),   # #ffeb59 Yellow (15m)
        (20.0,  (255, 158, 59)),   # #ff9e3b Orange (20m)
        (40.0,  (232, 63, 37)),    # #e83f25 Red (40m)
        (60.0,  (153, 0, 0)),      # #990000 Dark Red (60m)
    ]

    if depth <= stops[0][0]:
        r, g, b = stops[0][1]
    elif depth >= stops[-1][0]:
        r, g, b = stops[-1][1]
    else:
        for i in range(len(stops) - 1):
            d0, c0 = stops[i]
            d1, c1 = stops[i + 1]
            if d0 <= depth <= d1:
                t = (depth - d0) / (d1 - d0)
                r = int(c0[0] + t * (c1[0] - c0[0]))
                g = int(c0[1] + t * (c1[1] - c0[1]))
                b = int(c0[2] + t * (c1[2] - c0[2]))
                break

    return f"#{r:02x}{g:02x}{b:02x}"


def get_groundwater_color(raw_status: str, depth_meters: float = None, view_mode: str = "depth") -> str:
    """
    Returns the standardized hex color for a given status or depth using scientific gradient.
    """
    return get_scientific_groundwater_color(depth_meters=depth_meters, raw_status=raw_status, view_mode=view_mode)


def get_groundwater_badge_style(raw_status: str, depth_meters: float = None) -> Dict[str, str]:
    """
    Returns the badge style properties for rendering UI badges.
    """
    cat = normalize_groundwater_category(raw_status, depth_meters)
    return GROUNDWATER_CATEGORIES.get(cat, GROUNDWATER_CATEGORIES["Healthy"])


def get_groundwater_interpretation(category_key: str, depth_meters: Optional[float] = None) -> str:
    """
    Returns scientific guidance for a given category.
    """
    cat = normalize_groundwater_category(category_key, depth_meters)
    cat_info = GROUNDWATER_CATEGORIES.get(cat, GROUNDWATER_CATEGORIES["Healthy"])
    return cat_info["description"]


# Centralized Trend Color Mappings
TREND_COLORS = {
    "Groundwater Recovering": {"color": "#10b981", "badge": "success", "bg": "rgba(16, 185, 129, 0.15)", "label": "Groundwater Recovering"},
    "Groundwater Declining": {"color": "#ef4444", "badge": "danger", "bg": "rgba(239, 68, 68, 0.15)", "label": "Groundwater Declining"},
    "Stable": {"color": "#3b82f6", "badge": "info", "bg": "rgba(59, 130, 246, 0.15)", "label": "Stable"},
    "Unknown": {"color": "#94a3b8", "badge": "neutral", "bg": "rgba(148, 163, 184, 0.15)", "label": "Unknown"}
}


def get_trend_color_props(trend_label: str) -> Dict[str, str]:
    """
    Returns standardized color, badge style, and background styling for trend labels:
    - Groundwater Recovering: Green (#10b981)
    - Groundwater Declining: Red (#ef4444)
    - Stable: Neutral / Blue (#3b82f6)
    """
    clean = str(trend_label).strip().lower()
    if "recovering" in clean or "upward" in clean or "recharge" in clean:
        return TREND_COLORS["Groundwater Recovering"]
    elif "declining" in clean or "falling" in clean or "deplet" in clean:
        return TREND_COLORS["Groundwater Declining"]
    elif "stable" in clean:
        return TREND_COLORS["Stable"]
    return TREND_COLORS["Unknown"]
