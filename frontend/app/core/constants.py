"""
Application-wide Constants for AquaMind AI Frontend.
Maintains route identifiers, cache keys, pagination parameters, and connection defaults.
"""

# Application Metadata Constants
APP_ID = "aquamind-ai-frontend"
DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 100

# Connection Defaults
DEFAULT_API_TIMEOUT = 10  # Seconds
MAX_API_RETRIES = 3

# Page and Routing Identifiers
class RouteNames:
    HOME = "home"
    DASHBOARD = "dashboard"
    CROP_RECOMMENDATION = "crop_recommendation"
    WEATHER = "weather_insights"
    GROUNDWATER = "groundwater_analytics"
    REPORTS = "reports"
    SETTINGS = "user_management"

# Session State and Cache Keys
class CacheKeys:
    DISTRICTS_LIST = "cache_districts_list"
    WEATHER_FORECAST = "cache_weather_forecast"
    GROUNDWATER_TRENDS = "cache_groundwater_trends"

# Local Storage Keys (for future cookies or session indicators)
class StorageKeys:
    USER_PREFERENCES = "aquamind_user_prefs"
    REMEMBER_ME = "aquamind_remember_token"
