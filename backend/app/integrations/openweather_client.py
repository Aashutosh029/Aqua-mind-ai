import httpx
from typing import Any, Dict
from app.core.config import settings
from app.core.logger import logger
from app.core.exceptions import WeatherIntegrationError

class OpenWeatherClient:
    """
    Client for OpenWeather API integration.
    """
    def __init__(self) -> None:
        self.api_key = settings.OPENWEATHER_API_KEY
        self.base_url = "https://api.openweathermap.org/data/2.5/weather"
        self.timeout = 10.0

    async def get_live_weather(self, city_name: str) -> Dict[str, Any]:
        """
        Fetches live weather from OpenWeather for the given city.
        Retries once on transient failures (network exceptions or 5xx server errors).
        """
        # Restrict to India/Rajasthan specifically to ensure correct location resolution
        query_city = f"{city_name},IN"
        params = {
            "q": query_city,
            "appid": self.api_key,
            "units": "metric",
            "lang": "en"
        }
        
        logger.info(f"[OPENWEATHER CLIENT] Sending live weather request for city: {query_city}")
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            retries = 1
            for attempt in range(retries + 1):
                try:
                    response = await client.get(self.base_url, params=params)
                    logger.info(f"[OPENWEATHER CLIENT] Received response with status code: {response.status_code}")
                    
                    # If server error (5xx), treat as transient failure and trigger retry
                    if response.status_code >= 500:
                        response.raise_for_status()
                        
                    # Handle other status codes
                    if response.status_code == 401:
                        logger.error("[OPENWEATHER CLIENT] Invalid OpenWeather API Key (401)")
                        raise WeatherIntegrationError("Invalid OpenWeather API Key configured.", status_code=502)
                    elif response.status_code == 404:
                        logger.error(f"[OPENWEATHER CLIENT] City not found on OpenWeather: {query_city} (404)")
                        raise WeatherIntegrationError(f"City '{city_name}' not found on OpenWeather.", status_code=404)
                    elif response.status_code == 429:
                        logger.error("[OPENWEATHER CLIENT] OpenWeather API Rate Limited (429)")
                        raise WeatherIntegrationError("OpenWeather API rate limit exceeded. Please try again later.", status_code=429)
                        
                    response.raise_for_status()
                    return response.json()
                    
                except (httpx.TimeoutException, httpx.NetworkError, httpx.HTTPStatusError) as exc:
                    # Check if we should retry
                    if attempt < retries:
                        logger.warning(
                            f"[OPENWEATHER CLIENT] Transient error encountered on attempt {attempt + 1}: {exc}. "
                            "Retrying..."
                        )
                        continue
                        
                    # Otherwise map to clear service exceptions
                    if isinstance(exc, httpx.TimeoutException):
                        logger.error("[OPENWEATHER CLIENT] Connection to OpenWeather timed out.")
                        raise WeatherIntegrationError("Connection to OpenWeather timed out.", status_code=504)
                    elif isinstance(exc, httpx.HTTPStatusError):
                        logger.error(f"[OPENWEATHER CLIENT] HTTP error occurred: {exc.response.status_code}")
                        raise WeatherIntegrationError(
                            f"OpenWeather API returned a failure status: {exc.response.status_code}", 
                            status_code=502
                        )
                    else:
                        logger.error(f"[OPENWEATHER CLIENT] Network connection failure: {exc}")
                        raise WeatherIntegrationError("Network error occurred while connecting to OpenWeather.", status_code=502)
                        
                except WeatherIntegrationError:
                    raise
                except Exception as exc:
                    logger.error(f"[OPENWEATHER CLIENT] Unexpected exception encountered: {exc}")
                    raise WeatherIntegrationError("Unexpected error during live weather retrieval.", status_code=502)

open_weather_client = OpenWeatherClient()
