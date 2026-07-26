"""
Services package for the AquaMind AI Frontend.
Encapsulates API call structures and data transport boundaries for backend services.
"""
from app.services.api_client import APIClient
from app.config.settings import settings
from app.services.weather_service import WeatherService
from app.services.groundwater_service import GroundwaterService
from app.services.crop_service import CropService

# Create the standard client for other resource services
api_client = APIClient(
    base_url=settings.BACKEND_API_URL,
    timeout_seconds=settings.REQUEST_TIMEOUT
)

weather_service = WeatherService(api_client=api_client)
groundwater_service = GroundwaterService(api_client=api_client)
crop_service = CropService(api_client=api_client)
