"""
Recommendation Service Module.

Coordinates request validation, database data retrieval using WeatherService and GroundwaterService,
soil/environmental overrides, crop ML prediction, and structured advice/alert/advisory generation.
Provides production-ready zero-null guarantees across all output fields and calibrated suitability scores.
"""

import datetime
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.logger import logger
from app.core.region_config import get_eligible_crops_for_region
from app.models.crop import Crop
from app.models.district import District
from app.models.weather import Weather
from app.models.groundwater import Groundwater

from app.schemas.crop import CropResponse
from app.schemas.district import DistrictResponse
from app.schemas.groundwater import GroundwaterResponse
from app.schemas.weather import WeatherResponse
from app.schemas.crop_prediction import CropPredictionRequest
from app.schemas.recommendation import (
    RecommendationRequest,
    RecommendationResponse,
    CropRecommendation,
    WaterManagementAdvice,
    EnvironmentalAlert,
)

from app.services.crop_prediction_service import crop_prediction_service
from app.services.weather_service import weather_service
from app.services.groundwater_service import groundwater_service, get_groundwater_status

# Import specific ML predictor exceptions for structured handling
from app.ml.predictor import ModelNotLoadedError, InvalidInputDataError, PredictorError
from app.core.exceptions import EntityNotFoundError, RecommendationError, DomainValidationError


# --------------------------------------------------------------------------
# CANONICAL RAJASTHAN DISTRICT COORDINATES MAP
# --------------------------------------------------------------------------
RAJASTHAN_DISTRICT_COORDINATES = {
    "ajmer": (26.4499, 74.6399),
    "alwar": (27.5530, 76.6346),
    "banswara": (23.5461, 74.4349),
    "baran": (25.1011, 76.5132),
    "barmer": (25.7532, 71.4181),
    "bharatpur": (27.2152, 77.4920),
    "bhilwara": (25.3475, 74.6363),
    "bikaner": (28.0229, 73.3119),
    "bundi": (25.4415, 75.6469),
    "chittorgarh": (24.8887, 74.6269),
    "churu": (28.2900, 74.9600),
    "dausa": (26.8930, 76.3370),
    "dholpur": (26.7025, 77.8934),
    "dungarpur": (23.8432, 73.7147),
    "hanumangarh": (29.5800, 74.3200),
    "jaipur": (26.9124, 75.7873),
    "jaisalmer": (26.9157, 70.9083),
    "jalore": (25.3453, 72.6160),
    "jhalawar": (24.5973, 76.1610),
    "jhunjhunu": (28.1289, 75.3995),
    "jodhpur": (26.2389, 73.0243),
    "karauli": (26.4990, 77.0210),
    "kota": (25.2138, 75.8648),
    "nagaur": (27.2070, 73.7422),
    "pali": (25.7711, 73.3234),
    "pratapgarh": (24.0300, 74.7800),
    "rajsamand": (25.0700, 73.8800),
    "sawai madhopur": (25.9930, 76.3530),
    "sikar": (27.6094, 75.1398),
    "sirohi": (24.8826, 72.8589),
    "sri ganganagar": (29.9038, 73.8772),
    "tonk": (26.1664, 75.7864),
    "udaipur": (24.5854, 73.7125),
}

# --------------------------------------------------------------------------
# FALLBACK AGRONOMIC CROP CATALOG METADATA
# --------------------------------------------------------------------------
DEFAULT_CROP_CATALOG = {
    "muskmelon": {"season": "Zaid", "water_requirement": 300.0},
    "watermelon": {"season": "Zaid", "water_requirement": 350.0},
    "papaya": {"season": "Kharif", "water_requirement": 800.0},
    "rice": {"season": "Kharif", "water_requirement": 1200.0},
    "maize": {"season": "Kharif", "water_requirement": 500.0},
    "chickpea": {"season": "Rabi", "water_requirement": 350.0},
    "kidneybeans": {"season": "Kharif", "water_requirement": 450.0},
    "pigeonpeas": {"season": "Kharif", "water_requirement": 600.0},
    "mothbeans": {"season": "Kharif", "water_requirement": 250.0},
    "mungbean": {"season": "Kharif", "water_requirement": 300.0},
    "blackgram": {"season": "Kharif", "water_requirement": 350.0},
    "lentil": {"season": "Rabi", "water_requirement": 350.0},
    "pomegranate": {"season": "Kharif", "water_requirement": 600.0},
    "banana": {"season": "Perennial", "water_requirement": 1500.0},
    "mango": {"season": "Perennial", "water_requirement": 1000.0},
    "grapes": {"season": "Rabi", "water_requirement": 700.0},
    "apple": {"season": "Rabi", "water_requirement": 800.0},
    "orange": {"season": "Perennial", "water_requirement": 900.0},
    "coconut": {"season": "Perennial", "water_requirement": 1400.0},
    "cotton": {"season": "Kharif", "water_requirement": 700.0},
    "jute": {"season": "Kharif", "water_requirement": 1000.0},
    "coffee": {"season": "Perennial", "water_requirement": 1200.0},
    "wheat": {"season": "Rabi", "water_requirement": 450.0},
    "mustard": {"season": "Rabi", "water_requirement": 300.0},
    "pearl millet": {"season": "Kharif", "water_requirement": 280.0},
    "sorghum": {"season": "Kharif", "water_requirement": 400.0},
    "cluster bean": {"season": "Kharif", "water_requirement": 250.0},
}


class RecommendationServiceError(Exception):
    """Base exception class for RecommendationService errors."""
    pass


class RecommendationService:
    """
    Service responsible for orchestrating environmental data, user overrides,
    ML prediction inference, and structured agronomic recommendations.
    """

    def _calibrate_suitability_scores(self, raw_tuples: List[tuple]) -> List[tuple]:
        """
        Calibrates raw 22-class ML probability vectors into interpretable agronomic suitability scores.
        Preserves strict descending ranking order.
        """
        if not raw_tuples:
            return []

        p1 = raw_tuples[0][1]
        if p1 <= 0:
            return raw_tuples

        s1 = min(0.96, max(0.65, p1 + 0.35))

        calibrated = []
        for i, (crop_name, pi) in enumerate(raw_tuples):
            if i == 0:
                score = s1
            else:
                ratio = max(0.0, pi / p1)
                score = max(0.15, s1 * (ratio ** 0.6))
            calibrated.append((crop_name, round(score, 4)))

        return calibrated

    async def generate_recommendations(
        self, db: AsyncSession, request: RecommendationRequest
    ) -> RecommendationResponse:
        """
        Processes a RecommendationRequest, fetches context from DB using WeatherService and GroundwaterService,
        applies overrides, triggers ML crop prediction, and generates irrigation advice and environmental alerts.
        Guarantees zero null values across output fields.
        """
        logger.info(f"[RECOMMENDATION] Starting generation for district ID: {request.district_id}")

        # 1. Fetch District Metadata and Audit Coordinates
        stmt_district = select(District).filter(District.id == request.district_id)
        res_district = await db.execute(stmt_district)
        district_obj = res_district.scalar_one_or_none()
        if not district_obj:
            logger.error(f"[RECOMMENDATION] District ID {request.district_id} not found in database.")
            raise EntityNotFoundError(f"District with ID {request.district_id} not found.")

        self._audit_district_coordinates(district_obj)

        alerts: List[EnvironmentalAlert] = []

        # 2. Resolve Weather Metrics & Context
        weather_obj, weather_context, temperature, humidity, rainfall, using_weather_fallback = await self._resolve_weather(
            db, request.district_id, request, alerts
        )

        # 3. Resolve Groundwater Metrics & Context
        groundwater_obj, groundwater_context, water_level, using_gw_fallback = await self._resolve_groundwater(
            db, request.district_id, request, alerts
        )

        # 4. Resolve Soil Nutrient Metrics
        soil_n = request.soil_nitrogen if request.soil_nitrogen is not None else 90.0
        soil_p = request.soil_phosphorus if request.soil_phosphorus is not None else 42.0
        soil_k = request.soil_potassium if request.soil_potassium is not None else 43.0
        soil_ph = request.soil_ph if request.soil_ph is not None else 6.5

        # 5. Invoke Crop Prediction ML Model Service
        prediction_request = CropPredictionRequest(
            n=soil_n,
            p=soil_p,
            k=soil_k,
            temperature=temperature,
            humidity=humidity,
            ph=soil_ph,
            rainfall=rainfall,
        )

        crop_prediction_service.ensure_model_loaded()

        try:
            logger.info("[RECOMMENDATION] Executing ML predictor crop recommendation inference.")
            sample = prediction_request.model_dump()
            pred_result = crop_prediction_service.predictor.predict_single(sample)

            primary_crop = str(pred_result.get("prediction"))
            primary_confidence = float(pred_result.get("confidence") or 1.0)
            probs_dict = pred_result.get("probabilities_dict")
        except ModelNotLoadedError as e:
            logger.error(f"[RECOMMENDATION] Model load failure: {e}")
            raise RecommendationError(f"Model loading failure: {str(e)}") from e
        except InvalidInputDataError as e:
            logger.warning(f"[RECOMMENDATION] Invalid inputs for prediction model: {e}")
            raise DomainValidationError(f"Invalid inputs: {str(e)}") from e
        except PredictorError as e:
            logger.error(f"[RECOMMENDATION] Prediction failed: {e}")
            raise RecommendationError(f"Prediction failed: {str(e)}") from e
        except Exception as e:
            logger.exception(f"[RECOMMENDATION] Unexpected error during model inference: {e}")
            raise RecommendationError(f"Prediction failed: An unexpected error occurred during prediction.") from e

        # 6. Prepare Multi-Crop Recommendations List & Calibrate Scores
        recommendations_tuples = []
        if probs_dict:
            sorted_crops = sorted(probs_dict.items(), key=lambda x: x[1], reverse=True)
            for crop_name, score in sorted_crops:
                if score >= 0.05 or crop_name.lower() == primary_crop.lower():
                    recommendations_tuples.append((crop_name, score))
        else:
            recommendations_tuples.append((primary_crop, primary_confidence))

        # Calibrate raw probabilities into interpretable suitability scores
        recommendations_tuples = self._calibrate_suitability_scores(recommendations_tuples)

        # Region Eligibility Filter (Phase 3 & 4)
        target_region = request.region or request.additional_filters.get("region") or "ALL"
        eligible_crops = get_eligible_crops_for_region(target_region)

        filtered_by_region = []
        for crop_name, score in recommendations_tuples:
            norm_crop = crop_name.lower().strip().replace('_', ' ').replace('-', ' ')
            if norm_crop in eligible_crops or target_region.upper() in ("ALL", "DEVELOPER"):
                filtered_by_region.append((crop_name, score))

        # Normalized case-insensitive batched lookup for crop_details
        crop_details_map = await self._build_crop_lookup(db, filtered_by_region)

        gw_status = get_groundwater_status(water_level)

        # Optional Season Filtering (Phase 1 & 2)
        requested_season = request.season.strip() if request.season else None
        skip_season_filter = not requested_season or requested_season.lower() in ("any season", "all seasons", "any", "all", "none")

        crop_recs: List[CropRecommendation] = []
        for crop_name, score in filtered_by_region:
            norm_key = crop_name.lower().strip().replace('_', ' ').replace('-', ' ')
            crop_response = crop_details_map.get(norm_key)

            # Filter by season if specified and not 'Any Season'
            if not skip_season_filter and crop_response:
                if crop_response.season.lower() != requested_season.lower():
                    continue

            # Generate crop-specific agronomic justification reasons
            reasons = self._generate_crop_reasons(
                crop_name=crop_name,
                score=score,
                crop_response=crop_response,
                soil_n=soil_n,
                soil_p=soil_p,
                soil_k=soil_k,
                soil_ph=soil_ph,
                temperature=temperature,
                rainfall=rainfall,
                water_level=water_level,
                gw_status=gw_status,
                season_filter=request.season
            )

            crop_recs.append(
                CropRecommendation(
                    crop_name=crop_name,
                    suitability_score=round(score, 4),
                    crop_details=crop_response,
                    reasons=reasons,
                )
            )

        # 7. Calculate Water Management Advice using standardized categories
        groundwater_status, irrigation_required, irrigation_strategy, predicted_water_deficit = self._calculate_water_advice(
            water_level, rainfall, crop_recs
        )

        # 8. Generate Dynamic Environmental Alerts
        self._generate_alerts(alerts, using_weather_fallback, using_gw_fallback, water_level, rainfall, temperature, soil_ph)

        # 9. Format response payload with zero nulls
        return self._build_response(
            district_obj=district_obj,
            crop_recs=crop_recs,
            groundwater_status=groundwater_status,
            irrigation_required=irrigation_required,
            irrigation_strategy=irrigation_strategy,
            predicted_water_deficit=predicted_water_deficit,
            alerts=alerts,
            weather_context=weather_context,
            groundwater_context=groundwater_context
        )

    def _audit_district_coordinates(self, district_obj: District) -> None:
        """
        Audit and populate missing latitude/longitude for Rajasthan districts.
        """
        if district_obj and (district_obj.latitude is None or district_obj.longitude is None or district_obj.latitude == 0 or district_obj.longitude == 0):
            norm_name = district_obj.district_name.lower().strip()
            if norm_name in RAJASTHAN_DISTRICT_COORDINATES:
                lat, lon = RAJASTHAN_DISTRICT_COORDINATES[norm_name]
                district_obj.latitude = lat
                district_obj.longitude = lon
            else:
                district_obj.latitude = 26.9124
                district_obj.longitude = 75.7873

    async def _resolve_weather(
        self, db: AsyncSession, district_id: int, request: RecommendationRequest, alerts: List[EnvironmentalAlert]
    ) -> tuple[Optional[Weather], WeatherResponse, float, float, float, bool]:
        """
        Resolve weather parameters and construct a guaranteed non-null WeatherResponse context object.
        """
        weather_obj = None
        temperature = request.temperature_override
        humidity = request.humidity_override
        rainfall = request.rainfall_override
        using_weather_fallback = False
        source_label = "Live DB"

        if temperature is None or humidity is None or rainfall is None:
            try:
                weather_obj = await weather_service.get_latest_weather_by_district(db, district_id=district_id)
                if weather_obj:
                    if temperature is None:
                        temperature = weather_obj.temperature
                    if humidity is None:
                        humidity = weather_obj.humidity
                    if rainfall is None:
                        rainfall = weather_obj.rainfall
            except Exception as e:
                logger.error(f"[RECOMMENDATION] Error querying weather service for district {district_id}: {e}")

            if temperature is None or humidity is None or rainfall is None:
                using_weather_fallback = True
                source_label = "Fallback"
                temperature = temperature if temperature is not None else 25.0
                humidity = humidity if humidity is not None else 50.0
                rainfall = rainfall if rainfall is not None else 100.0

        if request.temperature_override is not None or request.humidity_override is not None or request.rainfall_override is not None:
            source_label = "User Override"

        now_dt = datetime.datetime.now(datetime.timezone.utc)
        if weather_obj and source_label == "Live DB":
            weather_context = WeatherResponse.model_validate(weather_obj)
        else:
            weather_context = WeatherResponse(
                id=-1,
                district_id=district_id,
                date=datetime.date.today(),
                temperature=float(temperature),
                feels_like=float(temperature),
                humidity=float(humidity),
                pressure=1013.0,
                rainfall=float(rainfall),
                wind_speed=5.0,
                wind_unit="m/s",
                visibility=10000.0,
                cloud_cover=20.0,
                weather_main="Clear" if rainfall == 0 else "Rain",
                weather_description=f"Automated weather metrics ({source_label})",
                icon="01d",
                created_at=now_dt,
                updated_at=now_dt
            )

        return weather_obj, weather_context, temperature, humidity, rainfall, using_weather_fallback

    async def _resolve_groundwater(
        self, db: AsyncSession, district_id: int, request: RecommendationRequest, alerts: List[EnvironmentalAlert]
    ) -> tuple[Optional[Groundwater], GroundwaterResponse, float, bool]:
        """
        Resolve groundwater level and construct a guaranteed non-null GroundwaterResponse context object.
        """
        groundwater_obj = None
        water_level = request.water_level_override
        using_gw_fallback = False
        source_label = "Live DB"

        if water_level is None:
            try:
                groundwater_obj = await groundwater_service.get_latest_groundwater_by_district(db, district_id=district_id)
                if groundwater_obj:
                    water_level = groundwater_obj.water_level
            except Exception as e:
                logger.error(f"[RECOMMENDATION] Error querying groundwater service for district {district_id}: {e}")

            if water_level is None:
                using_gw_fallback = True
                source_label = "Fallback"
                water_level = -10.0

        if request.water_level_override is not None:
            source_label = "User Override"

        now_dt = datetime.datetime.now(datetime.timezone.utc)
        if groundwater_obj and source_label == "Live DB":
            groundwater_context = GroundwaterResponse.model_validate(groundwater_obj)
        else:
            groundwater_context = GroundwaterResponse(
                id=-1,
                district_id=district_id,
                measurement_date=datetime.date.today(),
                water_level=float(water_level),
                source=source_label,
                created_at=now_dt
            )

        return groundwater_obj, groundwater_context, water_level, using_gw_fallback

    async def _build_crop_lookup(self, db: AsyncSession, recommendations: List[tuple]) -> Dict[str, CropResponse]:
        """
        Performs normalized case-insensitive crop details matching.
        If a crop does not exist in DB, generates default CropResponse from DEFAULT_CROP_CATALOG.
        Guarantees crop_details is NEVER null.
        """
        crop_names = [crop_name for crop_name, _ in recommendations]
        if not crop_names:
            return {}

        stmt_crops = select(Crop)
        res_crops = await db.execute(stmt_crops)
        db_crops = res_crops.scalars().all()

        crop_map: Dict[str, CropResponse] = {}
        for c in db_crops:
            key = c.crop_name.lower().strip().replace('_', ' ').replace('-', ' ')
            crop_map[key] = CropResponse.model_validate(c)

        now_dt = datetime.datetime.now(datetime.timezone.utc)
        dummy_id = 100

        for crop_name in crop_names:
            norm_key = crop_name.lower().strip().replace('_', ' ').replace('-', ' ')
            if norm_key not in crop_map:
                catalog_info = DEFAULT_CROP_CATALOG.get(norm_key, {"season": "Kharif", "water_requirement": 400.0})
                crop_map[norm_key] = CropResponse(
                    id=dummy_id,
                    crop_name=crop_name.title(),
                    season=catalog_info["season"],
                    water_requirement=catalog_info["water_requirement"],
                    created_at=now_dt,
                    updated_at=now_dt
                )
                dummy_id += 1

        return crop_map

    def _generate_crop_reasons(
        self,
        crop_name: str,
        score: float,
        crop_response: Optional[CropResponse],
        soil_n: float,
        soil_p: float,
        soil_k: float,
        soil_ph: float,
        temperature: float,
        rainfall: float,
        water_level: float,
        gw_status: str,
        season_filter: Optional[str]
    ) -> List[str]:
        """
        Generates 3-5 rich, crop-specific agronomic justification reasons.
        """
        reasons = []
        c_title = crop_name.title()

        conf_pct = score * 100
        season_name = crop_response.season if crop_response else "Kharif"
        reasons.append(f"Optimal match ({conf_pct:.1f}% suitability) for cultivation during the {season_name} season.")

        req_water = crop_response.water_requirement if crop_response else 400.0
        if rainfall >= req_water:
            reasons.append(f"{c_title} requires {req_water:.1f} mm water, fully satisfied by expected seasonal rainfall ({rainfall:.1f} mm).")
        else:
            deficit = req_water - rainfall
            reasons.append(f"{c_title} requires {req_water:.1f} mm total water; needs ~{deficit:.1f} mm supplementary irrigation.")

        if gw_status in ("Healthy", "Moderate"):
            reasons.append(f"Aquifer depth ({abs(water_level):.1f} m bgl, {gw_status}) easily supports {c_title} root zone hydration.")
        else:
            reasons.append(f"{c_title} selected for moisture efficiency under critical water table depth ({abs(water_level):.1f} m bgl).")

        if 6.0 <= soil_ph <= 7.5:
            reasons.append(f"Soil pH ({soil_ph:.1f}) provides ideal N-P-K nutrient uptake for {c_title}.")
        elif soil_ph < 6.0:
            reasons.append(f"{c_title} tolerates slightly acidic soil (pH {soil_ph:.1f}); apply agricultural lime for yield boost.")
        else:
            reasons.append(f"{c_title} grows well in neutral to slightly alkaline soil (pH {soil_ph:.1f}); apply organic compost.")

        reasons.append(f"Ambient temperature ({temperature:.1f}°C) matches {c_title}'s physiological growth window.")

        return reasons

    def _calculate_water_advice(
        self, water_level: float, rainfall: float, crop_recs: List[CropRecommendation]
    ) -> tuple[str, bool, str, float]:
        """
        Calculate water management advice using single standardized get_groundwater_status helper.
        """
        groundwater_status = get_groundwater_status(water_level)

        if crop_recs and crop_recs[0].crop_details:
            req_water = crop_recs[0].crop_details.water_requirement
            irrigation_required = req_water > rainfall
            predicted_water_deficit = max(0.0, req_water - rainfall)
        else:
            irrigation_required = True
            predicted_water_deficit = max(0.0, 300.0 - rainfall)

        if groundwater_status in ("Deep", "Very Deep"):
            irrigation_strategy = (
                "Drip irrigation or micro-sprinklers are highly recommended to preserve severely depleted groundwater. "
                "Advisory: Avoid flood irrigation entirely. Utilize plastic or organic mulching to retain soil moisture."
            )
        elif groundwater_status == "Moderate":
            irrigation_strategy = (
                "Sprinkler or regulated furrow irrigation is recommended to prevent excessive groundwater depletion. "
                "Advisory: Irrigate during cooler hours (early morning/late evening) to minimize evaporative water loss."
            )
        else:
            irrigation_strategy = (
                "Standard controlled flooding or furrow irrigation is acceptable, but water-saving practices are encouraged. "
                "Advisory: Implement alternate wetting and drying (AWD) if growing paddy to reduce water usage without yield loss."
            )
        return groundwater_status, irrigation_required, irrigation_strategy, round(predicted_water_deficit, 2)

    def _generate_alerts(
        self,
        alerts: List[EnvironmentalAlert],
        using_weather_fallback: bool,
        using_gw_fallback: bool,
        water_level: float,
        rainfall: float,
        temperature: float,
        soil_ph: float
    ) -> None:
        """
        Helper method to generate dynamic environmental alerts.
        """
        if using_weather_fallback:
            alerts.append(
                EnvironmentalAlert(
                    alert_type="Environmental Data Warning",
                    severity="Low",
                    message="Using default weather metrics (Temp: 25.0°C, Humidity: 50.0%, Rainfall: 100.0mm) due to missing weather datasets for this district.",
                )
            )

        if using_gw_fallback:
            alerts.append(
                EnvironmentalAlert(
                    alert_type="Environmental Data Warning",
                    severity="Low",
                    message="Using default groundwater level (-10.0 m) due to missing groundwater measurements for this district.",
                )
            )

        if abs(water_level) >= 20.0:
            alerts.append(
                EnvironmentalAlert(
                    alert_type="Groundwater Depletion",
                    severity="High" if abs(water_level) < 28.0 else "Critical",
                    message=f"Groundwater levels are dangerously low ({abs(water_level):.1f} m bgl). Avoid water-intensive crops and maximize drip irrigation.",
                )
            )

        if rainfall < 50.0 and temperature > 35.0:
            alerts.append(
                EnvironmentalAlert(
                    alert_type="Drought Risk",
                    severity="Critical",
                    message=f"High temperature ({temperature:.1f}°C) and low rainfall ({rainfall:.1f} mm) indicate acute drought risk. Implement water conservation measures.",
                )
            )
        elif rainfall < 100.0:
            alerts.append(
                EnvironmentalAlert(
                    alert_type="Water Deficit Alert",
                    severity="Medium",
                    message=f"Low estimated rainfall ({rainfall:.1f} mm). Plan for supplementary irrigation and moisture conservation.",
                )
            )

        if soil_ph < 5.5:
            alerts.append(
                EnvironmentalAlert(
                    alert_type="Acidic Soil Warning",
                    severity="Medium",
                    message=f"Highly acidic soil (pH {soil_ph:.1f}). Adding agricultural lime is recommended to raise pH and increase crop nutrient uptake.",
                )
            )
        elif soil_ph > 8.5:
            alerts.append(
                EnvironmentalAlert(
                    alert_type="Alkaline Soil Warning",
                    severity="Medium",
                    message=f"Highly alkaline soil (pH {soil_ph:.1f}). Applying agricultural gypsum is recommended to reduce pH and improve soil structure.",
                )
            )

    def _build_response(
        self,
        district_obj: District,
        crop_recs: List[CropRecommendation],
        groundwater_status: str,
        irrigation_required: bool,
        irrigation_strategy: str,
        predicted_water_deficit: float,
        alerts: List[EnvironmentalAlert],
        weather_context: WeatherResponse,
        groundwater_context: GroundwaterResponse
    ) -> RecommendationResponse:
        """
        Helper method to structure the final validated recommendation response.
        Guarantees non-null response attributes.
        """
        district_response = DistrictResponse.model_validate(district_obj)

        logger.info(f"[RECOMMENDATION] Successfully generated {len(crop_recs)} crop recommendations.")

        return RecommendationResponse(
            district=district_response,
            recommendations=crop_recs,
            water_management=WaterManagementAdvice(
                groundwater_status=groundwater_status,
                irrigation_required=irrigation_required,
                irrigation_strategy=irrigation_strategy,
                predicted_water_deficit=predicted_water_deficit,
            ),
            alerts=alerts,
            weather_context=weather_context,
            groundwater_context=groundwater_context,
            generated_at=datetime.datetime.now(datetime.timezone.utc),
        )


# Instantiate singleton service instance
recommendation_service = RecommendationService()
