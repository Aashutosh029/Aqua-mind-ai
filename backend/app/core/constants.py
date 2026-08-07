# Groundwater Critical Level Thresholds (Depth in meters bgl)
class GroundwaterThresholds:
    OVER_EXPLOITED = 28.0
    CRITICAL = 20.0
    SEMI_CRITICAL = 12.0
    NORMAL = 6.0


class GroundwaterCategories:
    HEALTHY = "Healthy"
    MODERATE = "Moderate"
    DEEP = "Deep"
    VERY_DEEP = "Very Deep"
    
    ALL_CATEGORIES = {HEALTHY, MODERATE, DEEP, VERY_DEEP}


# Legacy label translation map for backward compatibility
LEGACY_GROUNDWATER_STATUS_MAP = {
    "safe": GroundwaterCategories.HEALTHY,
    "healthy": GroundwaterCategories.HEALTHY,
    "semi-critical": GroundwaterCategories.MODERATE,
    "semi critical": GroundwaterCategories.MODERATE,
    "moderate": GroundwaterCategories.MODERATE,
    "critical": GroundwaterCategories.DEEP,
    "deep": GroundwaterCategories.DEEP,
    "over-exploited": GroundwaterCategories.VERY_DEEP,
    "over exploited": GroundwaterCategories.VERY_DEEP,
    "very deep": GroundwaterCategories.VERY_DEEP,
    "very-deep": GroundwaterCategories.VERY_DEEP,
}


# Canonical Crop Season Definitions
class CropSeasons:
    KHARIF = "Kharif"
    RABI = "Rabi"
    ZAID = "Zaid"
    PERENNIAL = "Perennial"
    
    ALL_SEASONS = {KHARIF, RABI, ZAID, PERENNIAL}


# Standardized Telemetry & Feature Units
class TelemetryUnits:
    TEMPERATURE = "°C"
    HUMIDITY = "%"
    RAINFALL_DAILY = "mm/day"
    RAINFALL_SEASONAL = "mm/season"
    GROUNDWATER_DEPTH = "m bgl"


# Default Soil Parameters
class SoilDefaults:
    NITROGEN = 90.0
    PHOSPHORUS = 42.0
    POTASSIUM = 43.0
    SOIL_PH = 6.5


# ML Readiness Thresholds
class MLReadinessThresholds:
    MIN_YEARS_COVERED = 20
    MIN_OBSERVATIONS = 50
    MAX_VARIANCE = 40.0

