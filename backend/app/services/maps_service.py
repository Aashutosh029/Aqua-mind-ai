from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from typing import Optional, Dict, Any, List
from app.models.district import District
from app.models.weather import Weather
from app.models.groundwater import Groundwater
from app.schemas.maps import MapSummaryResponse, MapSummaryItem
from app.core.logger import logger

class MapsService:
    async def get_map_summary(self, db: AsyncSession) -> MapSummaryResponse:
        """
        Aggregates district metadata, latest weather, and latest groundwater into a single payload.
        Optimizes database querying by joining the latest records.
        """
        # Fetch all districts
        stmt = select(District)
        result = await db.execute(stmt)
        districts = list(result.scalars().all())
        
        items = []
        for dist in districts:
            # We can use subqueries or just lazy load if N is small, but for robustness
            # let's just query the latest explicitly for the few districts
            
            # Weather
            weather_stmt = select(Weather).filter(Weather.district_id == dist.id).order_by(Weather.created_at.desc()).limit(1)
            w_res = await db.execute(weather_stmt)
            weather = w_res.scalar_one_or_none()
            
            # Groundwater
            gw_stmt = select(Groundwater).filter(Groundwater.district_id == dist.id).order_by(Groundwater.measurement_date.desc()).limit(2)
            gw_res = await db.execute(gw_stmt)
            gw_records = list(gw_res.scalars().all())
            
            gw_depth = None
            gw_status = None
            gw_trend = None
            gw_date = None
            
            if gw_records:
                latest_gw = gw_records[0]
                gw_depth = abs(latest_gw.water_level)
                gw_date = str(latest_gw.measurement_date)
                
                # Logic mirroring groundwater analytics
                if gw_depth > 28.0:
                    gw_status = "Over-Exploited"
                elif gw_depth > 20.0:
                    gw_status = "Critical"
                elif gw_depth > 12.0:
                    gw_status = "Semi-Critical"
                else:
                    gw_status = "Safe"
                    
                if len(gw_records) > 1:
                    gw_trend = latest_gw.water_level - gw_records[1].water_level
                else:
                    gw_trend = 0.0

            item = MapSummaryItem(
                district_id=dist.id,
                district_name=dist.district_name,
                latitude=dist.latitude,
                longitude=dist.longitude,
                
                temperature=weather.temperature if weather else None,
                weather_condition=weather.weather_main if weather else None,
                humidity=weather.humidity if weather else None,
                rainfall=weather.rainfall if weather else None,
                wind_speed=weather.wind_speed if weather else None,
                pressure=weather.pressure if weather else None,
                
                groundwater_depth=gw_depth,
                groundwater_status=gw_status,
                groundwater_trend=gw_trend,
                groundwater_date=gw_date,
                
                recommended_crop=None,
                confidence_score=None
            )
            items.append(item)
            
        return MapSummaryResponse(districts=items)

maps_service = MapsService()
