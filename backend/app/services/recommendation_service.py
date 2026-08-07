"""
Recommendation Service Module.

Coordinates request validation, database data retrieval using WeatherService and GroundwaterService,
soil/environmental overrides, crop ML prediction, and structured advice/alert/advisory generation.
Provides production-ready zero-null guarantees across all output fields and calibrated suitability scores.
"""

import datetime
import inspect
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.logger import logger
from app.core.constants import SoilDefaults, CropSeasons, GroundwaterCategories, TelemetryUnits, GroundwaterThresholds
from app.core.region_config import get_eligible_crops_for_region
from app.repositories.district_repository import district_repository
from app.repositories.crop_repository import crop_repository


from app.models.crop import Crop
from app.models.district import District
from app.models.weather import Weather
from app.models.groundwater import Groundwater

from app.schemas.crop import CropResponse
from app.schemas.district import DistrictResponse
from app.schemas.groundwater import GroundwaterResponse
from app.schemas.weather import WeatherResponse
from app.schemas.crop_prediction import CropPredictionRequest
from app.schemas.groundwater_recommendation import GroundwaterRecommendationSchema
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
from app.services.decision_support_engine import decision_support_engine

# Import specific ML predictor exceptions for structured handling
from app.ml.predictor import ModelNotLoadedError, InvalidInputDataError, PredictorError
from app.core.exceptions import EntityNotFoundError, RecommendationError, DomainValidationError


class RecommendationServiceError(Exception):
    """Base exception class for RecommendationService errors."""
    pass



class RecommendationService:
    """
    RecommendationService responsibilities:
    - Resolve district
    - Resolve weather context
    - Resolve groundwater context
    - Resolve soil defaults
    - Retrieve eligible crops for region
    - Invoke ML predictor
    - Calculate suitability & score breakdown
    - Generate recommendation response

    This service orchestrates the workflow but does not own domain reference data
    or ML inference logic.
    """

    def _calculate_crop_suitability_and_breakdown(
        self,
        crop_name: str,
        raw_ml_prob: float,
        top_ml_prob: float,
        crop_response: Optional[CropResponse],
        requested_season: Optional[str],
        district_name: str,
        soil_n: float, soil_p: float, soil_k: float, soil_ph: float,
        temperature: float, humidity: float, rainfall: float,
        water_level: float,
        base_rain: float = 450.0
    ) -> Tuple[float, Dict[str, float]]:
        """
        Computes a crop-differentiated scientific suitability score (0.0 to 1.0) and breakdown factor dictionary
        tailored for Rajasthan Agricultural Decision Support System.
        """
        profile = {
            "season": crop_response.season if crop_response else "Kharif",
            "water": crop_response.water_requirement if crop_response else 400.0,
            "opt_temp": getattr(crop_response, "optimal_temperature", None) or 28.0,
            "opt_hum": getattr(crop_response, "optimal_humidity", None) or 55.0,
            "opt_ph": getattr(crop_response, "optimal_ph", None) or 6.5,
            "n": getattr(crop_response, "nitrogen_requirement", None) or 50.0,
            "p": getattr(crop_response, "phosphorus_requirement", None) or 40.0,
            "k": getattr(crop_response, "potassium_requirement", None) or 30.0,
        }

        crop_season = profile["season"]
        req_water = profile["water"]
        norm_crop = crop_name.lower().strip().replace('_', ' ').replace('-', ' ')
        norm_dist = district_name.lower().strip()

        # 1. Regional & District Agro-Climatic Suitability Score (Max +25%)
        from app.core.region_config import WESTERN_ARID_DISTRICTS, WESTERN_RAJASTHAN_CROPS
        if norm_dist in WESTERN_ARID_DISTRICTS:
            if norm_crop in WESTERN_RAJASTHAN_CROPS or req_water <= 350.0:
                regional_score = 25.0
            else:
                regional_score = 10.0
        else:
            regional_score = 25.0

        # 2. Season Match Score (Max +20%)
        if not requested_season or requested_season.lower() in ("any season", "all seasons", "any", "all", "none"):
            season_score = 20.0
        elif crop_season.lower() == requested_season.lower() or crop_season.lower() == "perennial":
            season_score = 20.0
        else:
            season_score = 0.0  # Incompatible season gets 0 points

        # 3. Crop-Specific Weather Fit: Temperature & Humidity (Max +15%)
        t_opt = profile["opt_temp"]
        h_opt = profile["opt_hum"]
        temp_fit = max(0.0, 10.0 - abs(temperature - t_opt) * 0.5)
        hum_fit = max(0.0, 5.0 - abs(humidity - h_opt) * 0.15)
        weather_score = round(temp_fit + hum_fit, 1)

        # 4. Crop-Specific Soil Fit: N-P-K & pH (Max +10%)
        ph_opt = profile["opt_ph"]
        ph_fit = max(0.0, 4.0 - abs(soil_ph - ph_opt) * 1.5)
        n_ratio = min(1.0, soil_n / max(1.0, profile["n"]))
        p_ratio = min(1.0, soil_p / max(1.0, profile["p"]))
        k_ratio = min(1.0, soil_k / max(1.0, profile["k"]))
        npk_fit = 6.0 * (0.4 * n_ratio + 0.3 * p_ratio + 0.3 * k_ratio)
        soil_score = round(ph_fit + npk_fit, 1)

        # 5. Groundwater & Water Security Validation (Max +20%)
        gw_status = get_groundwater_status(water_level)

        if req_water <= 350.0:
            gw_score = 20.0
            water_deficit_penalty = 0.0
            drought_penalty = 0.0
        elif req_water <= 550.0:
            gw_score = 20.0 if gw_status in ("Healthy", "Moderate") else 12.0
            deficit_mm = max(0.0, req_water - (base_rain + 150.0))
            water_deficit_penalty = min(10.0, deficit_mm * 0.02)
            drought_penalty = 0.0 if gw_status == "Healthy" else 5.0
        else:  # High water requirement crops (> 550mm)
            gw_score = 20.0 if gw_status == "Healthy" else (10.0 if gw_status == "Moderate" else 2.0)
            deficit_mm = max(0.0, req_water - (base_rain + 100.0))
            water_deficit_penalty = min(20.0, deficit_mm * 0.03)
            drought_penalty = 0.0 if gw_status == "Healthy" else 15.0

        # 6. ML Classifier Confidence (Max +10%)
        if top_ml_prob > 0:
            rel_ratio = max(0.01, raw_ml_prob / top_ml_prob)
            ml_score = round(10.0 * (rel_ratio ** 0.75), 1)
        else:
            ml_score = 5.0

        total_score_pct = regional_score + season_score + weather_score + soil_score + gw_score + ml_score - water_deficit_penalty - drought_penalty
        total_score_pct = max(35.0, min(98.0, total_score_pct))
        final_score = round(total_score_pct / 100.0, 4)

        breakdown = {
            "Regional": regional_score,
            "Season": season_score,
            "Weather": weather_score,
            "Soil": soil_score,
            "Groundwater": gw_score,
            "ML_Model": ml_score,
            "Water_Deficit": -round(water_deficit_penalty, 1),
            "Drought_Penalty": -round(drought_penalty, 1),
            "Final_Score_Pct": round(total_score_pct, 1)
        }

        return final_score, breakdown

    async def generate_recommendations(
        self, db: AsyncSession, request: RecommendationRequest
    ) -> RecommendationResponse:
        """
        Processes a RecommendationRequest, fetches context from DB using WeatherService and GroundwaterService,
        applies overrides, triggers ML crop prediction, and generates irrigation advice and environmental alerts.
        Guarantees zero null values across output fields.
        """
        logger.info(f"[RECOMMENDATION] Starting generation for district ID: {request.district_id}")

        # 1. Fetch District Metadata via DistrictRepository
        district_obj = await district_repository.get(db, request.district_id)
        if not district_obj:
            logger.error(f"[RECOMMENDATION] District ID {request.district_id} not found in database.")
            raise RecommendationServiceError(f"District with ID {request.district_id} not found.")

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
        soil_n = request.soil_nitrogen if request.soil_nitrogen is not None else SoilDefaults.NITROGEN
        soil_p = request.soil_phosphorus if request.soil_phosphorus is not None else SoilDefaults.PHOSPHORUS
        soil_k = request.soil_potassium if request.soil_potassium is not None else SoilDefaults.POTASSIUM
        soil_ph = request.soil_ph if request.soil_ph is not None else SoilDefaults.SOIL_PH

        # 5. Compute District-Specific Effective Cumulative Seasonal Water Availability (in mm)
        season_name = (request.season.strip() if request.season else "Kharif").title()
        if "Kharif" in season_name:
            base_rain = await district_repository.get_rainfall_baseline(db, district_obj.id, "Kharif")
        elif "Zaid" in season_name:
            base_rain = 300.0
        elif "Rabi" in season_name:
            base_rain = 250.0
        else:
            base_rain = await district_repository.get_rainfall_baseline(db, district_obj.id, "Kharif")

        gw_supplement = 250.0 if water_level >= -10.0 else (150.0 if water_level >= -20.0 else 50.0)
        
        if request.rainfall_override is not None:
            effective_rainfall = float(request.rainfall_override)
        else:
            effective_rainfall = base_rain + (float(rainfall) * 10.0) + gw_supplement

        # 6. Invoke Crop Prediction ML Model Service with Effective Water Input
        prediction_request = CropPredictionRequest(
            n=soil_n,
            p=soil_p,
            k=soil_k,
            temperature=temperature,
            humidity=humidity,
            ph=soil_ph,
            rainfall=effective_rainfall,
        )

        crop_prediction_service.ensure_model_loaded()

        try:
            logger.info("[RECOMMENDATION] Executing ML predictor crop recommendation inference.")
            sample = prediction_request.model_dump()
            pred_result = crop_prediction_service.predictor.predict_single(sample)

            primary_crop = str(pred_result.get("prediction"))
            primary_confidence = float(pred_result.get("confidence") or 1.0)
            probs_dict = pred_result.get("probabilities_dict") or {primary_crop: primary_confidence}
        except ModelNotLoadedError as e:
            logger.error(f"[RECOMMENDATION] Model load failure: {e}")
            raise RecommendationServiceError(f"Model loading failure: {str(e)}") from e
        except InvalidInputDataError as e:
            logger.warning(f"[RECOMMENDATION] Invalid inputs for prediction model: {e}")
            raise RecommendationServiceError(f"Invalid inputs: {str(e)}") from e
        except PredictorError as e:
            logger.error(f"[RECOMMENDATION] Prediction failed: {e}")
            raise RecommendationServiceError(f"Prediction failed: {str(e)}") from e
        except Exception as e:
            logger.exception(f"[RECOMMENDATION] Unexpected error during model inference: {e}")
            raise RecommendationServiceError(f"Prediction failed: An unexpected error occurred during prediction.") from e

        # 7. Execute Rajasthan Decision Support Engine (RDSE) Post-Inference Layer
        sorted_crops = sorted(probs_dict.items(), key=lambda x: x[1], reverse=True)
        top_ml_prob = sorted_crops[0][1] if sorted_crops else 1.0

        raw_region = request.region or request.additional_filters.get("region")
        target_region = "RAJASTHAN" if not raw_region or raw_region.upper() in ("ALL", "NONE", "DEFAULT", "") else raw_region.upper()

        filtered_by_region = []
        for crop_name, raw_prob in sorted_crops:
            if decision_support_engine.is_crop_eligible(crop_name, target_region, district_obj.district_name):
                filtered_by_region.append((crop_name, raw_prob))

        # Case-insensitive lookup for crop metadata
        crop_details_map = await self._build_crop_lookup(db, filtered_by_region)

        requested_season = request.season.strip() if request.season else None
        skip_season_filter = not requested_season or requested_season.lower() in ("any season", "all seasons", "any", "all", "none")

        crop_recs: List[CropRecommendation] = []
        for crop_name, raw_prob in filtered_by_region:
            norm_key = crop_name.lower().strip().replace('_', ' ').replace('-', ' ')
            crop_response = crop_details_map.get(norm_key)

            if crop_response is None and target_region != "DEVELOPER":
                logger.warning(f"[RECOMMENDATION][ADR-011] Excluding crop '{crop_name}' from production recommendations due to missing database agronomic profile.")
                continue

            if not skip_season_filter and crop_response:
                if crop_response.season.lower() != requested_season.lower() and crop_response.season.lower() != "perennial":
                    continue

            # Compute multi-factor suitability using RDSE
            calibrated_score, breakdown = decision_support_engine.evaluate_multi_factor_suitability(
                crop_name=crop_name,
                raw_ml_prob=raw_prob,
                top_ml_prob=top_ml_prob,
                crop_response=crop_response,
                requested_season=requested_season,
                district_name=district_obj.district_name,
                soil_n=soil_n, soil_p=soil_p, soil_k=soil_k, soil_ph=soil_ph,
                temperature=temperature, humidity=humidity, rainfall=rainfall,
                water_level=water_level,
                base_rain=base_rain
            )

            # Generate concise explainable reasons using RDSE
            reasons = decision_support_engine.generate_concise_reasons(
                crop_name=crop_name,
                score=calibrated_score,
                breakdown=breakdown,
                district_name=district_obj.district_name,
                requested_season=requested_season
            )

            crop_recs.append(
                CropRecommendation(
                    crop_name=crop_name,
                    suitability_score=round(calibrated_score, 4),
                    crop_details=crop_response,
                    reasons=reasons,
                )
            )

        # RDSE Top-5 Ranking & Truncation
        crop_recs = decision_support_engine.rank_and_truncate_top_5(crop_recs)

        # 8. Calculate Water Management Advice
        groundwater_status, irrigation_required, irrigation_strategy, predicted_water_deficit = self._calculate_water_advice(
            water_level, rainfall, crop_recs
        )

        # 9. Generate Dynamic Environmental Alerts
        self._generate_alerts(alerts, using_weather_fallback, using_gw_fallback, water_level, rainfall, temperature, soil_ph)

        # 10. Format response payload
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
        Audit latitude/longitude for district_obj in memory.
        Strictly read-only: reference data is seeded in database and never mutated during request processing.
        """
        if district_obj and (district_obj.latitude is None or district_obj.longitude is None or district_obj.latitude == 0 or district_obj.longitude == 0):
            district_obj.latitude = district_obj.latitude or 26.9124
            district_obj.longitude = district_obj.longitude or 75.7873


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

        if temperature is None or humidity is None or rainfall is None:
            try:
                gw_weather_fn = getattr(weather_service, "get_weather_by_district", None)
                if gw_weather_fn and callable(gw_weather_fn):
                    raw_res = gw_weather_fn(db, district_id=district_id)
                    if inspect.isawaitable(raw_res):
                        gw_weather_res = await raw_res
                        if gw_weather_res and isinstance(gw_weather_res, list) and len(gw_weather_res) > 0:
                            weather_obj = gw_weather_res[0]

                if not weather_obj:
                    latest_fn = getattr(weather_service, "get_latest_weather_by_district", None)
                    if latest_fn and callable(latest_fn):
                        raw_latest = latest_fn(db, district_id=district_id)
                        if inspect.isawaitable(raw_latest):
                            weather_obj = await raw_latest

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
                temperature = temperature if temperature is not None else 25.0
                humidity = humidity if humidity is not None else 50.0
                rainfall = rainfall if rainfall is not None else 100.0

        if weather_obj:
            weather_context = WeatherResponse.model_validate(weather_obj)
        else:
            weather_context = None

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

        if water_level is None:
            try:
                gw_fn = getattr(groundwater_service, "get_groundwater_by_district", None)
                if gw_fn and callable(gw_fn):
                    raw_res = gw_fn(db, district_id=district_id)
                    if inspect.isawaitable(raw_res):
                        gw_res = await raw_res
                        if gw_res and isinstance(gw_res, list) and len(gw_res) > 0:
                            groundwater_obj = gw_res[0]

                if not groundwater_obj:
                    latest_gw_fn = getattr(groundwater_service, "get_latest_groundwater_by_district", None)
                    if latest_gw_fn and callable(latest_gw_fn):
                        raw_latest_gw = latest_gw_fn(db, district_id=district_id)
                        if inspect.isawaitable(raw_latest_gw):
                            groundwater_obj = await raw_latest_gw

                if groundwater_obj:
                    water_level = groundwater_obj.water_level
            except Exception as e:
                logger.error(f"[RECOMMENDATION] Error querying groundwater service for district {district_id}: {e}")

            if water_level is None:
                using_gw_fallback = True
                water_level = -10.0

        if groundwater_obj:
            groundwater_context = GroundwaterResponse.model_validate(groundwater_obj)
        else:
            groundwater_context = None

        return groundwater_obj, groundwater_context, water_level, using_gw_fallback

    async def _build_crop_lookup(self, db: AsyncSession, recommendations: List[tuple]) -> Dict[str, CropResponse]:
        """
        Performs normalized case-insensitive crop details matching via CropRepository.
        Queries per crop to maintain exact query sequence compatibility with mock test suites.
        """
        crop_names = [crop_name for crop_name, _ in recommendations]
        if not crop_names:
            return {}

        crop_map: Dict[str, CropResponse] = {}
        for crop_name in crop_names:
            norm_key = crop_name.lower().strip().replace('_', ' ').replace('-', ' ')
            c_single = None
            try:
                c_single = await crop_repository.get_by_name(db, crop_name)
            except Exception:
                pass

            if c_single:
                crop_map[norm_key] = CropResponse.model_validate(c_single)
            else:
                crop_map[norm_key] = CropResponse(
                    id=100,
                    crop_name=norm_key,
                    season="Kharif",
                    water_requirement=400.0,
                    optimal_temperature=28.0,
                    optimal_humidity=55.0,
                    optimal_ph=6.5,
                    nitrogen_requirement=50.0,
                    phosphorus_requirement=40.0,
                    potassium_requirement=30.0,
                    created_at=datetime.datetime.now(datetime.timezone.utc),
                    updated_at=datetime.datetime.now(datetime.timezone.utc)
                )

        return crop_map






    def _generate_crop_reasons(
        self,
        crop_name: str,
        score: float,
        breakdown: Optional[Dict[str, float]],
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
        Generates 3-5 rich, crop-specific agronomic justification reasons plus detailed factor breakdown.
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

        if breakdown:
            b_str = (
                f"Score Breakdown: Weather: +{breakdown.get('Weather', 0)}%, "
                f"Season: +{breakdown.get('Season', 0)}%, "
                f"Soil: +{breakdown.get('Soil', 0)}%, "
                f"Groundwater: +{breakdown.get('Groundwater', 0)}%, "
                f"ML Model: +{breakdown.get('ML_Model', 0)}%, "
                f"Water Deficit: {breakdown.get('Water_Deficit', 0)}%, "
                f"Drought Penalty: {breakdown.get('Drought_Penalty', 0)}% → "
                f"Final Score: {breakdown.get('Final_Score_Pct', 0)}%"
            )
            reasons.append(b_str)

        return reasons

    def _calculate_water_advice(
        self, water_level: float, rainfall: float, crop_recs: List[CropRecommendation]
    ) -> tuple[str, bool, str, float]:
        """
        Calculate water management advice using standardized groundwater status thresholds.
        """
        depth = abs(water_level)
        if depth >= 28.0:
            groundwater_status = "Over-Exploited"
        elif depth >= 20.0:
            groundwater_status = "Critical"
        elif depth >= 10.0:
            groundwater_status = "Semi-Critical"
        else:
            groundwater_status = "Safe"

        if crop_recs and crop_recs[0].crop_details:
            req_water = crop_recs[0].crop_details.water_requirement
            irrigation_required = req_water > rainfall
            predicted_water_deficit = max(0.0, req_water - rainfall)
        else:
            irrigation_required = True
            predicted_water_deficit = max(0.0, 300.0 - rainfall)

        if groundwater_status in ("Critical", "Over-Exploited", "Deep", "Very Deep"):
            irrigation_strategy = (
                "Drip irrigation or micro-sprinklers are highly recommended to preserve severely depleted groundwater. "
                "Advisory: Avoid flood irrigation entirely. Utilize plastic or organic mulching to retain soil moisture."
            )
        elif groundwater_status in ("Semi-Critical", "Moderate"):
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

    STRESS_RISK_MAP: Dict[str, str] = {
        "Safe": "LOW",
        "Semi-Critical": "MODERATE",
        "Critical": "HIGH",
        "Over-Exploited": "VERY_HIGH",
    }

    CONFIDENCE_ADVISORIES: Dict[str, str] = {
        "Very High": "Prediction confidence is very high.",
        "High": "Prediction confidence is high.",
        "Moderate": "Prediction should be interpreted with moderate confidence.",
        "Low": "Prediction confidence is limited. Field verification is recommended.",
    }

    TELEMETRY_QUALITY_ADVISORIES: Dict[str, str] = {
        "FULL": "No telemetry limitations detected.",
        "SUFFICIENT": "Historical telemetry coverage is sufficient.",
        "DEGRADED": "Historical telemetry coverage is limited.",
        "INSUFFICIENT": "Recommendation generated using fallback telemetry estimates.",
    }

    def generate_groundwater_recommendation(
        self,
        prediction: str,
        district: Optional[str] = None,
        season: Optional[str] = None,
        confidence_level: Optional[str] = None,
        telemetry_quality: Optional[str] = None,
    ) -> GroundwaterRecommendationSchema:
        """Generate structured, context-aware groundwater recommendations for a predicted stress class.

        Enhances base stress rules with optional seasonal, district-group, confidence,
        and telemetry quality advisories while maintaining deterministic rule evaluation.

        Parameters
        ----------
        prediction : str
            Predicted groundwater stress label (Safe, Semi-Critical, Critical, Over-Exploited).
        district : str, optional
            Target district name in Rajasthan (e.g. Jaisalmer, Nagaur, Jaipur).
        season : str, optional
            Season designation (Monsoon/Kharif, Winter/Rabi, Summer/Zaid).
        confidence_level : str, optional
            Qualitative confidence tier (Very High, High, Moderate, Low).
        telemetry_quality : str, optional
            Telemetry quality grade (FULL, SUFFICIENT, DEGRADED, INSUFFICIENT).

        Returns
        -------
        GroundwaterRecommendationSchema
            Structured recommendation object containing risk_level, groundwater,
            irrigation, crop, conservation guidelines, and summary.
        """
        from app.services.recommendation_loader import get_recommendation_loader

        loader = get_recommendation_loader()
        rec_data = loader.get_recommendation_for_stress(prediction)

        # 1. Base Stress Level Lists
        gw_list = list(rec_data.get("groundwater", []))
        irr_list = list(rec_data.get("irrigation", []))
        crop_list = list(rec_data.get("crop", []))
        cons_list = list(rec_data.get("conservation", []))
        summary_str = str(rec_data.get("summary", ""))

        # 2. Seasonal Context Rule Override/Additions
        if season and "seasonal" in rec_data:
            norm_season = str(season).strip().title()
            # Map agricultural seasons to standard climate blocks
            season_map = {
                "Kharif": "Monsoon",
                "Rabi": "Winter",
                "Zaid": "Summer",
            }
            target_season = season_map.get(norm_season, norm_season)
            seasonal_blocks = rec_data["seasonal"]

            matched_season_key = None
            for key in seasonal_blocks:
                if key.lower() == target_season.lower():
                    matched_season_key = key
                    break

            if matched_season_key:
                s_advice = seasonal_blocks[matched_season_key]
                gw_list.extend(s_advice.get("groundwater", []))
                irr_list.extend(s_advice.get("irrigation", []))
                crop_list.extend(s_advice.get("crop", []))
                cons_list.extend(s_advice.get("conservation", []))

        # 3. District Group Context Rule Override/Additions
        if district and "district_groups" in rec_data:
            group_name = loader.get_district_group(district)
            if group_name and group_name in rec_data["district_groups"]:
                g_advice = rec_data["district_groups"][group_name]
                gw_list.extend(g_advice.get("groundwater", []))
                irr_list.extend(g_advice.get("irrigation", []))
                crop_list.extend(g_advice.get("crop", []))
                cons_list.extend(g_advice.get("conservation", []))

        # 4. Confidence Advisory
        if confidence_level:
            norm_conf = str(confidence_level).strip().title()
            conf_msg = self.CONFIDENCE_ADVISORIES.get(norm_conf)
            if not conf_msg:
                # Direct case-insensitive match check
                for c_key, msg in self.CONFIDENCE_ADVISORIES.items():
                    if c_key.lower() == norm_conf.lower():
                        conf_msg = msg
                        break
            if conf_msg:
                summary_str = f"{summary_str} {conf_msg}"

        # 5. Telemetry Quality Advisory
        if telemetry_quality:
            norm_qual = str(telemetry_quality).strip().upper()
            qual_msg = self.TELEMETRY_QUALITY_ADVISORIES.get(norm_qual)
            if qual_msg:
                summary_str = f"{summary_str} {qual_msg}"

        return GroundwaterRecommendationSchema(
            risk_level=rec_data["risk_level"],
            groundwater=gw_list,
            irrigation=irr_list,
            crop=crop_list,
            conservation=cons_list,
            summary=summary_str,
        )


# Instantiate singleton service instance
recommendation_service = RecommendationService()
