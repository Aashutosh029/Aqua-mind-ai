from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from typing import List, Optional

from app.models.ai_report import AIReport
from app.models.district import District
from app.models.weather import Weather
from app.models.groundwater import Groundwater
from app.services.gemini_service import gemini_service
from app.core.prompts import AI_REPORT_USER_PROMPT_TEMPLATE
from app.core.logger import logger

class AIReportService:
    async def get_reports_for_user(self, db: AsyncSession, user_id: UUID) -> List[AIReport]:
        stmt = select(AIReport).filter(AIReport.user_id == user_id).order_by(AIReport.created_at.desc())
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_report_by_id(self, db: AsyncSession, report_id: UUID, user_id: UUID) -> Optional[AIReport]:
        stmt = select(AIReport).filter(AIReport.id == report_id, AIReport.user_id == user_id)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()
        
    async def delete_report(self, db: AsyncSession, report_id: UUID, user_id: UUID) -> bool:
        report = await self.get_report_by_id(db, report_id, user_id)
        if report:
            await db.delete(report)
            await db.commit()
            return True
        return False

    async def generate_report(self, db: AsyncSession, user_id: UUID, district_id: int) -> AIReport:
        # Fetch District
        d_res = await db.execute(select(District).filter(District.id == district_id))
        district = d_res.scalar_one_or_none()
        if not district:
            raise ValueError(f"District {district_id} not found.")

        # Fetch Weather
        w_res = await db.execute(select(Weather).filter(Weather.district_id == district_id).order_by(Weather.created_at.desc()).limit(1))
        weather = w_res.scalar_one_or_none()

        # Fetch Groundwater
        gw_res = await db.execute(select(Groundwater).filter(Groundwater.district_id == district_id).order_by(Groundwater.measurement_date.desc()).limit(2))
        gw_records = list(gw_res.scalars().all())
        
        gw_depth = "Unavailable"
        gw_status = "Unavailable"
        gw_trend = "Unavailable"
        gw_date = "Unavailable"
        
        if gw_records:
            latest_gw = gw_records[0]
            gw_depth = abs(latest_gw.water_level)
            gw_date = str(latest_gw.measurement_date)
            
            if gw_depth > 28.0: gw_status = "Over-Exploited"
            elif gw_depth > 20.0: gw_status = "Critical"
            elif gw_depth > 12.0: gw_status = "Semi-Critical"
            else: gw_status = "Safe"
                
            if len(gw_records) > 1:
                gw_trend = latest_gw.water_level - gw_records[1].water_level
            else:
                gw_trend = 0.0

        # Fetch Crop Recommendation (Table doesn't exist, using Unavailable)
        crop = None
        
        # Format Prompt
        prompt = AI_REPORT_USER_PROMPT_TEMPLATE.format(
            district_name=district.district_name,
            latitude=district.latitude or "Unknown",
            longitude=district.longitude or "Unknown",
            temperature=weather.temperature if weather else "Unavailable",
            weather_condition=weather.weather_main if weather else "Unavailable",
            humidity=weather.humidity if weather else "Unavailable",
            rainfall=weather.rainfall if weather else "Unavailable",
            wind_speed=weather.wind_speed if weather else "Unavailable",
            pressure=weather.pressure if weather else "Unavailable",
            groundwater_depth=gw_depth,
            groundwater_status=gw_status,
            groundwater_trend=gw_trend,
            groundwater_date=gw_date,
            recommended_crop=crop.crop.upper() if crop else "Unavailable",
            confidence_score=f"{crop.score * 100:.0f}%" if crop else "Unavailable"
        )
        
        # Call Gemini
        report_data = await gemini_service.generate_structured_report(prompt)
        
        # Save to DB
        report = AIReport(
            user_id=user_id,
            report_name=f"{district.district_name} District Analysis",
            report_type="Comprehensive",
            report_data=report_data
        )
        
        db.add(report)
        await db.commit()
        await db.refresh(report)
        return report

ai_report_service = AIReportService()
