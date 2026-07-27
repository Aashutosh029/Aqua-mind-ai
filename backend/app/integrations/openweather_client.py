import httpx
from typing import Any, Dict, Optional
from app.core.config import settings
from app.core.logger import logger
from app.core.exceptions import WeatherIntegrationError

class OpenWeatherClient:
    """
    Client for OpenWeather API integration.
    """
    def __init__(self) -> None:
        self.base_url = "https://api.openweathermap.org/data/2.5/weather"
        self.timeout = 10.0

    @property
    def api_key(self) -> str:
        """Dynamically fetch OPENWEATHER_API_KEY from environment settings."""
        return settings.OPENWEATHER_API_KEY

    async def get_live_weather_by_coords(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Fetches live weather from OpenWeather for specific geographic coordinates.
        """
        params = {
            "lat": float(lat),
            "lon": float(lon),
            "appid": self.api_key,
            "units": "metric",
            "lang": "en"
        }
        logger.info(f"[OPENWEATHER CLIENT] Requesting live weather by coordinates: lat={lat}, lon={lon}")
        return await self._execute_request(params)

    async def get_live_weather(self, city_name: str) -> Dict[str, Any]:
        """
        Fetches live weather from OpenWeather for the given city name.
        """
        query_city = f"{city_name},IN"
        params = {
            "q": query_city,
            "appid": self.api_key,
            "units": "metric",
            "lang": "en"
        }
        logger.info(f"[OPENWEATHER CLIENT] Requesting live weather by city name: {query_city}")
        return await self._execute_request(params)

    async def _execute_request(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Executes HTTP request to OpenWeather API with retry and detailed error mapping.
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            retries = 1
            for attempt in range(retries + 1):
                try:
                    response = await client.get(self.base_url, params=params)
                    logger.info(f"[OPENWEATHER CLIENT] OpenWeather HTTP status: {response.status_code}")
                    
                    if response.status_code >= 500:
                        response.raise_for_status()
                        
                    if response.status_code == 401:
                        logger.error("[OPENWEATHER CLIENT] Invalid OpenWeather API Key (401)")
                        raise WeatherIntegrationError("Invalid OpenWeather API Key configured.", status_code=502)
                    elif response.status_code == 404:
                        logger.error(f"[OPENWEATHER CLIENT] Location not found on OpenWeather: {params.get('q') or params} (404)")
                        raise WeatherIntegrationError("Location not found on OpenWeather.", status_code=404)
                    elif response.status_code == 429:
                        logger.error("[OPENWEATHER CLIENT] OpenWeather API Rate Limited (429)")
                        raise WeatherIntegrationError("OpenWeather API rate limit exceeded.", status_code=429)
                        
                    response.raise_for_status()
                    payload = response.json()
                    
                    # Log raw data for verification
                    main = payload.get("main", {})
                    weather = payload.get("weather", [{}])[0]
                    logger.info(
                        f"[OPENWEATHER CLIENT] Success: Temp={main.get('temp')}°C, "
                        f"FeelsLike={main.get('feels_like')}°C, Humidity={main.get('humidity')}%, "
                        f"Condition='{weather.get('main')} ({weather.get('description')})', "
                        f"Timestamp={payload.get('dt')}, City='{payload.get('name')}'"
                    )
                    return payload
                    
                except (httpx.TimeoutException, httpx.NetworkError, httpx.HTTPStatusError) as exc:
                    if attempt < retries:
                        logger.warning(f"[OPENWEATHER CLIENT] Transient error on attempt {attempt + 1}: {exc}. Retrying...")
                        continue
                        
                    if isinstance(exc, httpx.TimeoutException):
                        logger.error("[OPENWEATHER CLIENT] Connection to OpenWeather timed out.")
                        raise WeatherIntegrationError("Connection to OpenWeather timed out.", status_code=504)
                    elif isinstance(exc, httpx.HTTPStatusError):
                        logger.error(f"[OPENWEATHER CLIENT] HTTP error occurred: {exc.response.status_code}")
                        raise WeatherIntegrationError(f"OpenWeather API returned status: {exc.response.status_code}", status_code=502)
                    else:
                        logger.error(f"[OPENWEATHER CLIENT] Network connection failure: {exc}")
                        raise WeatherIntegrationError("Network error connecting to OpenWeather.", status_code=502)
                        
                except WeatherIntegrationError:
                    raise
                except Exception as exc:
                    logger.error(f"[OPENWEATHER CLIENT] Unexpected exception: {exc}")
                    raise WeatherIntegrationError("Unexpected error during live weather retrieval.", status_code=502)

open_weather_client = OpenWeatherClient()
