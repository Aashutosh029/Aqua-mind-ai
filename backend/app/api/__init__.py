from .auth import router as auth_router
from .users import router as users_router
from .diagnosis import router as diagnosis_router
from .health import router as health_router
from .ponds import router as ponds_router
from .recommendation import router as recommendation_router
from .sensors import router as sensors_router

# Newly added routers
from .district import router as district_router
from .crop import router as crop_router
from .weather import router as weather_router
from .groundwater import router as groundwater_router
from .groundwater_prediction import router as groundwater_prediction_router
from .maps import router as maps_router
from .ai_reports import router as ai_reports_router

__all__ = [
    "auth_router",
    "users_router",
    "diagnosis_router",
    "health_router",
    "ponds_router",
    "recommendation_router",
    "sensors_router",
    "district_router",
    "crop_router",
    "weather_router",
    "groundwater_router",
    "groundwater_prediction_router",
    "maps_router",
    "ai_reports_router"
]
