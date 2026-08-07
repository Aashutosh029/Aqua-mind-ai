from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, Dict, Any
from datetime import date, datetime, timezone, timedelta
from app.models.weather import Weather
from app.schemas.weather import WeatherCreate, WeatherUpdate
from app.services.base_service import BaseService
from app.core.logger import logger
from app.core.config import settings
from app.integrations.openweather_client import open_weather_client

class WeatherService(BaseService[Weather, WeatherCreate, WeatherUpdate]):
    open_weather_client = open_weather_client

    @property
    def weather_service(self):
        return self

    async def create_weather_record(self, db: AsyncSession, obj_in: WeatherCreate) -> Weather:
        return await self.create(db=db, obj_in=obj_in)

    async def get_weather(self, db: AsyncSession, weather_id: int) -> Weather:
        return await self.get(db=db, id=weather_id)

    async def get_weather_by_district(self, db: AsyncSession, district_id: int, skip: int = 0, limit: int = 100) -> list[Weather]:
        stmt = select(self.model).filter(self.model.district_id == district_id).offset(skip).limit(limit)
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_latest_weather_by_district(self, db: AsyncSession, district_id: int) -> Optional[Weather]:
        """
        Retrieve the latest weather record for a specific district, sorted by date in database.
        """
        stmt = select(self.model).filter(self.model.district_id == district_id).order_by(self.model.created_at.desc()).limit(1)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def update_weather(self, db: AsyncSession, weather_id: int, obj_in: WeatherUpdate) -> Weather:
        return await self.update(db=db, id=weather_id, obj_in=obj_in)

    async def delete_weather(self, db: AsyncSession, weather_id: int) -> Weather:
        return await self.delete(db=db, id=weather_id)

    async def fetch_live_weather(self, district: Any) -> Dict[str, Any]:
        """
        Fetches and normalizes live weather information for a given district from OpenWeather client.
        Uses geographic coordinates (lat/lon) when available for 100% location accuracy.
        """
        if getattr(district, "latitude", None) is not None and getattr(district, "longitude", None) is not None:
            data = await open_weather_client.get_live_weather_by_coords(district.latitude, district.longitude)
        else:
            city_name = getattr(district, "district_name", str(district))
            data = await open_weather_client.get_live_weather(city_name)
        
        main_info = data.get("main", {})
        wind_info = data.get("wind", {})
        rain_info = data.get("rain", {})
        weather_list = data.get("weather", [])
        weather_info = weather_list[0] if weather_list else {}
        
        normalized = {
            "temperature": float(main_info["temp"]) if "temp" in main_info and main_info["temp"] is not None else None,
            "feels_like": float(main_info["feels_like"]) if "feels_like" in main_info and main_info["feels_like"] is not None else None,
            "humidity": float(main_info["humidity"]) if "humidity" in main_info and main_info["humidity"] is not None else None,
            "pressure": float(main_info["pressure"]) if "pressure" in main_info and main_info["pressure"] is not None else None,
            "wind_speed": float(wind_info["speed"]) if "speed" in wind_info and wind_info["speed"] is not None else None,
            "wind_unit": "m/s",
            "rainfall": float(rain_info["1h"]) if "1h" in rain_info and rain_info["1h"] is not None else (float(rain_info["3h"]) if "3h" in rain_info and rain_info["3h"] is not None else 0.0),
            "visibility": float(data["visibility"]) if data.get("visibility") is not None and data["visibility"] != 0 else None,
            "cloud_cover": float(data["clouds"]["all"]) if data.get("clouds") and "all" in data["clouds"] and data["clouds"]["all"] is not None else None,
            "weather_main": str(weather_info.get("main", "")),
            "weather_description": str(weather_info.get("description", "")),
            "icon": str(weather_info.get("icon", "")),
            "timestamp": datetime.fromtimestamp(data.get("dt", 0), tz=timezone.utc)
        }
        
        logger.info(f"[WEATHER SERVICE] Successfully fetched & normalized live weather for: {getattr(district, 'district_name', district)}")
        return normalized

    async def sync_weather_for_district(self, db: AsyncSession, district: Any) -> Weather:
        """
        Checks the latest database weather record for today. If present, returns cached record.
        Otherwise, attempts to fetch live data from OpenWeather and stores a new row.
        If OpenWeather is unavailable or key is unconfigured/invalid, falls back to latest cached record or baseline telemetry.
        """
        # 1. Look up today's record (latest sorted by date)
        latest = await self.get_latest_weather_by_district(db, district_id=district.id)
        today_date = date.today()
        
        if latest:
            # Check if the cache is still valid based on WEATHER_CACHE_MINUTES configuration
            cache_expiry_limit = datetime.utcnow() - timedelta(minutes=settings.WEATHER_CACHE_MINUTES)
            if latest.created_at > cache_expiry_limit:
                logger.info(f"[WEATHER SERVICE] Cache HIT: Fresh record found (created_at {latest.created_at}, limit {cache_expiry_limit}) for district: {district.district_name}")
                return latest
            else:
                logger.info(f"[WEATHER SERVICE] Cache EXPIRED: Stale record created_at {latest.created_at} for district: {district.district_name}")
                
        logger.info(f"[WEATHER SERVICE] Cache MISS: Fetching live weather from OpenWeather for district: {district.district_name}")
        
        # 2. Try fetching live data from OpenWeather client
        try:
            live_data = await self.fetch_live_weather(district)
            
            weather_in = WeatherCreate(
                district_id=district.id,
                date=today_date,
                temperature=live_data["temperature"],
                feels_like=live_data["feels_like"],
                humidity=live_data["humidity"],
                pressure=live_data["pressure"],
                rainfall=live_data["rainfall"],
                wind_speed=live_data["wind_speed"],
                wind_unit=live_data["wind_unit"],
                visibility=live_data["visibility"],
                cloud_cover=live_data["cloud_cover"],
                weather_main=live_data["weather_main"],
                weather_description=live_data["weather_description"],
                icon=live_data["icon"]
            )
            
            new_record = await self.create_weather_record(db=db, obj_in=weather_in)
            logger.info(f"[WEATHER SERVICE] Database INSERT: New live weather record stored for district: {district.district_name}")
            return new_record
        except Exception as exc:
            logger.error(f"[WEATHER SERVICE] OpenWeather fetch failed for district '{getattr(district, 'district_name', district)}': {exc}")
            
            # If a cached record exists, return it during temporary network errors
            if latest:
                logger.info(f"[WEATHER SERVICE] Returning existing cached weather record for district: {district.district_name}")
                return latest

            # Do NOT insert fake baseline numbers into DB. Raise WeatherIntegrationError explicitly.
            from app.core.exceptions import WeatherIntegrationError
            raise WeatherIntegrationError(
                f"Live weather integration unavailable for district '{getattr(district, 'district_name', district)}': {exc}",
                status_code=502
            )


weather_service = WeatherService(Weather)

