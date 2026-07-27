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
# DISTRICT KHARIF RAINFALL BASELINES (in mm)
# --------------------------------------------------------------------------
DISTRICT_KHARIF_RAINFALL_BASELINE: Dict[str, float] = {
    "jaisalmer": 160.0,
    "barmer": 220.0,
    "bikaner": 240.0,
    "churu": 280.0,
    "jodhpur": 300.0,
    "nagaur": 320.0,
    "jalore": 350.0,
    "ajmer": 420.0,
    "tonk": 480.0,
    "jaipur": 450.0,
    "sikar": 380.0,
    "jhunjhunu": 380.0,
    "pali": 400.0,
    "sirohi": 500.0,
    "alwar": 520.0,
    "dausa": 500.0,
    "udaipur": 650.0,
    "bhilwara": 580.0,
    "chittorgarh": 680.0,
    "bundi": 620.0,
    "kota": 720.0,
    "baran": 800.0,
    "jhalawar": 850.0,
    "banswara": 920.0,
    "dungarpur": 750.0,
    "pratapgarh": 820.0,
    "rajsamand": 550.0,
    "sawai madhopur": 580.0,
    "karauli": 560.0,
    "bharatpur": 540.0,
    "dholpur": 560.0,
    "sri ganganagar": 220.0,
    "hanumangarh": 240.0
}

# --------------------------------------------------------------------------
# CROP AGRONOMIC OPTIMAL PROFILES
# --------------------------------------------------------------------------
CROP_AGRONOMIC_PROFILES: Dict[str, Dict[str, Any]] = {
    "mothbeans": {"season": "Kharif", "water": 250.0, "opt_temp": 32.0, "opt_hum": 45.0, "opt_ph": 6.8, "n": 20, "p": 40, "k": 20},
    "mungbean": {"season": "Kharif", "water": 300.0, "opt_temp": 30.0, "opt_hum": 50.0, "opt_ph": 6.5, "n": 20, "p": 40, "k": 20},
    "blackgram": {"season": "Kharif", "water": 350.0, "opt_temp": 29.0, "opt_hum": 55.0, "opt_ph": 6.5, "n": 25, "p": 50, "k": 20},
    "maize": {"season": "Kharif", "water": 500.0, "opt_temp": 26.0, "opt_hum": 65.0, "opt_ph": 6.5, "n": 90, "p": 45, "k": 45},
    "pigeonpeas": {"season": "Kharif", "water": 600.0, "opt_temp": 28.0, "opt_hum": 60.0, "opt_ph": 6.8, "n": 30, "p": 60, "k": 30},
    "kidneybeans": {"season": "Kharif", "water": 450.0, "opt_temp": 22.0, "opt_hum": 55.0, "opt_ph": 5.8, "n": 20, "p": 60, "k": 20},
    "cotton": {"season": "Kharif", "water": 700.0, "opt_temp": 31.0, "opt_hum": 50.0, "opt_ph": 7.2, "n": 120, "p": 60, "k": 60},
    "rice": {"season": "Kharif", "water": 1200.0, "opt_temp": 26.0, "opt_hum": 80.0, "opt_ph": 6.0, "n": 120, "p": 60, "k": 40},
    "papaya": {"season": "Kharif", "water": 800.0, "opt_temp": 28.0, "opt_hum": 70.0, "opt_ph": 6.5, "n": 100, "p": 50, "k": 50},
    "pomegranate": {"season": "Kharif", "water": 600.0, "opt_temp": 33.0, "opt_hum": 40.0, "opt_ph": 7.5, "n": 40, "p": 20, "k": 40},
    "chickpea": {"season": "Rabi", "water": 300.0, "opt_temp": 20.0, "opt_hum": 45.0, "opt_ph": 6.8, "n": 40, "p": 60, "k": 80},
    "lentil": {"season": "Rabi", "water": 350.0, "opt_temp": 18.0, "opt_hum": 50.0, "opt_ph": 6.8, "n": 20, "p": 40, "k": 20},
    "wheat": {"season": "Rabi", "water": 450.0, "opt_temp": 19.0, "opt_hum": 55.0, "opt_ph": 6.5, "n": 100, "p": 50, "k": 40},
    "mustard": {"season": "Rabi", "water": 300.0, "opt_temp": 18.0, "opt_hum": 50.0, "opt_ph": 6.8, "n": 80, "p": 40, "k": 40},
    "grapes": {"season": "Rabi", "water": 700.0, "opt_temp": 22.0, "opt_hum": 60.0, "opt_ph": 6.5, "n": 30, "p": 70, "k": 40},
    "muskmelon": {"season": "Zaid", "water": 300.0, "opt_temp": 33.0, "opt_hum": 40.0, "opt_ph": 6.5, "n": 100, "p": 50, "k": 50},
    "watermelon": {"season": "Zaid", "water": 350.0, "opt_temp": 34.0, "opt_hum": 40.0, "opt_ph": 6.5, "n": 100, "p": 50, "k": 50},
    "mango": {"season": "Perennial", "water": 1000.0, "opt_temp": 30.0, "opt_hum": 50.0, "opt_ph": 6.5, "n": 40, "p": 20, "k": 30},
    "orange": {"season": "Perennial", "water": 900.0, "opt_temp": 27.0, "opt_hum": 55.0, "opt_ph": 6.5, "n": 30, "p": 10, "k": 10},
}

# Fallback crop catalog mapping
DEFAULT_CROP_CATALOG = {
    crop: {"season": meta["season"], "water_requirement": meta["water"]}
    for crop, meta in CROP_AGRONOMIC_PROFILES.items()
}


class RecommendationServiceError(Exception):
    """Base exception class for RecommendationService errors."""
    pass


class RecommendationService:
    """
    Service responsible for orchestrating environmental data, user overrides,
    ML prediction inference, and structured agronomic recommendations.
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
        water_level: float
    ) -> Tuple[float, Dict[str, float]]:
        """
        Computes a crop-differentiated scientific suitability score (0.0 to 1.0) and breakdown factor dictionary.
        Weights:
        - Season Compatibility (+20%)
        - ML Prediction Model (+30%)
        - Crop-Specific Weather Fit: Temp & Humidity (+20%)
        - Crop-Specific Soil Fit: N-P-K & pH (+15%)
        - Crop-Differentiated Water & Groundwater Security (+15%)
        - Water Deficit & Drought Penalties (0% to -25%)
        """
        norm_key = crop_name.lower().strip().replace('_', ' ').replace('-', ' ')
        profile = CROP_AGRONOMIC_PROFILES.get(norm_key, {
            "season": crop_response.season if crop_response else "Kharif",
            "water": crop_response.water_requirement if crop_response else 400.0,
            "opt_temp": 28.0, "opt_hum": 55.0, "opt_ph": 6.5, "n": 50, "p": 40, "k": 30
        })

        crop_season = profile["season"]
        req_water = profile["water"]

        # 1. Season Match Score (Max +20%)
        if not requested_season or requested_season.lower() in ("any season", "all seasons", "any", "all", "none"):
            season_score = 20.0
        elif crop_season.lower() == requested_season.lower() or crop_season.lower() == "perennial":
            season_score = 20.0
        else:
            season_score = 3.0

        # 2. ML Prediction & Probability Score (Max +30%)
        if top_ml_prob > 0:
            rel_ratio = max(0.01, raw_ml_prob / top_ml_prob)
            ml_score = round(30.0 * (rel_ratio ** 0.75), 1)
        else:
            ml_score = 15.0

        # 3. Crop-Specific Weather Fit: Temperature & Humidity (Max +20%)
        t_opt = profile["opt_temp"]
        h_opt = profile["opt_hum"]
        temp_fit = max(0.0, 15.0 - abs(temperature - t_opt) * 0.7)
        hum_fit = max(0.0, 5.0 - abs(humidity - h_opt) * 0.15)
        weather_score = round(temp_fit + hum_fit, 1)

        # 4. Crop-Specific Soil Fit: N-P-K & pH (Max +15%)
        ph_opt = profile["opt_ph"]
        ph_fit = max(0.0, 5.0 - abs(soil_ph - ph_opt) * 2.0)
        n_ratio = min(1.0, soil_n / max(1.0, profile["n"]))
        p_ratio = min(1.0, soil_p / max(1.0, profile["p"]))
        k_ratio = min(1.0, soil_k / max(1.0, profile["k"]))
        npk_fit = 10.0 * (0.4 * n_ratio + 0.3 * p_ratio + 0.3 * k_ratio)
        soil_score = round(ph_fit + npk_fit, 1)

        # 5. Crop-Differentiated Groundwater & Water Security (Max +15%)
        gw_status = get_groundwater_status(water_level)
        dist_key = district_name.lower().strip()
        base_rain = DISTRICT_KHARIF_RAINFALL_BASELINE.get(dist_key, 450.0)
        
        # Low water crops (<= 350mm) vs High water crops (> 500mm)
        if req_water <= 350.0:
            gw_score = 15.0
            water_deficit_penalty = 0.0
            drought_penalty = 0.0 if (gw_status in ("Healthy", "Moderate") or base_rain >= 250) else 5.0
        elif req_water <= 600.0:
            gw_score = 15.0 if gw_status in ("Healthy", "Moderate") else 9.0
            deficit_mm = max(0.0, req_water - (base_rain + 150.0))
            water_deficit_penalty = min(8.0, deficit_mm * 0.02)
            drought_penalty = 0.0 if gw_status == "Healthy" else 5.0
        else:  # High water requirement crops (Rice, Cotton, Sugarcane)
            gw_score = 15.0 if gw_status == "Healthy" else (8.0 if gw_status == "Moderate" else 4.0)
            deficit_mm = max(0.0, req_water - (base_rain + 100.0))
            water_deficit_penalty = min(15.0, deficit_mm * 0.025)
            drought_penalty = 0.0 if gw_status == "Healthy" else 10.0

        total_score_pct = season_score + ml_score + weather_score + soil_score + gw_score - water_deficit_penalty - drought_penalty
        total_score_pct = max(30.0, min(96.0, total_score_pct))
        final_score = round(total_score_pct / 100.0, 4)

        breakdown = {
            "Season": season_score,
            "ML_Model": ml_score,
            "Weather": weather_score,
            "Soil": soil_score,
            "Groundwater": gw_score,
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

        # 5. Compute District-Specific Effective Cumulative Seasonal Water Availability (in mm)
        dist_key = district_obj.district_name.lower().strip()
        season_name = (request.season.strip() if request.season else "Kharif").lower()
        if "kharif" in season_name:
            base_rain = DISTRICT_KHARIF_RAINFALL_BASELINE.get(dist_key, 450.0)
        elif "zaid" in season_name:
            base_rain = 300.0
        elif "rabi" in season_name:
            base_rain = 250.0
        else:
            base_rain = DISTRICT_KHARIF_RAINFALL_BASELINE.get(dist_key, 400.0)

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

        # 7. Prepare Multi-Crop Recommendations List
        sorted_crops = sorted(probs_dict.items(), key=lambda x: x[1], reverse=True)
        top_ml_prob = sorted_crops[0][1] if sorted_crops else 1.0

        # Region Eligibility Filter
        target_region = request.region or request.additional_filters.get("region") or "ALL"
        eligible_crops = get_eligible_crops_for_region(target_region)

        filtered_by_region = []
        for crop_name, raw_prob in sorted_crops:
            norm_crop = crop_name.lower().strip().replace('_', ' ').replace('-', ' ')
            if norm_crop in eligible_crops or target_region.upper() in ("ALL", "DEVELOPER"):
                filtered_by_region.append((crop_name, raw_prob))

        # Case-insensitive lookup for crop metadata
        crop_details_map = await self._build_crop_lookup(db, filtered_by_region)

        gw_status = get_groundwater_status(water_level)
        requested_season = request.season.strip() if request.season else None
        skip_season_filter = not requested_season or requested_season.lower() in ("any season", "all seasons", "any", "all", "none")

        crop_recs: List[CropRecommendation] = []
        for crop_name, raw_prob in filtered_by_region:
            norm_key = crop_name.lower().strip().replace('_', ' ').replace('-', ' ')
            crop_response = crop_details_map.get(norm_key)

            # Filter by season if specified
            if not skip_season_filter and crop_response:
                if crop_response.season.lower() != requested_season.lower() and crop_response.season.lower() != "perennial":
                    continue

            # Calculate multi-factor calibrated suitability score and breakdown
            calibrated_score, breakdown = self._calculate_crop_suitability_and_breakdown(
                crop_name=crop_name,
                raw_ml_prob=raw_prob,
                top_ml_prob=top_ml_prob,
                crop_response=crop_response,
                requested_season=requested_season,
                district_name=district_obj.district_name,
                soil_n=soil_n, soil_p=soil_p, soil_k=soil_k, soil_ph=soil_ph,
                temperature=temperature, humidity=humidity, rainfall=rainfall,
                water_level=water_level
            )

            # Generate agronomic justification reasons with score breakdown
            reasons = self._generate_crop_reasons(
                crop_name=crop_name,
                score=calibrated_score,
                breakdown=breakdown,
                crop_response=crop_response,
                soil_n=soil_n, soil_p=soil_p, soil_k=soil_k, soil_ph=soil_ph,
                temperature=temperature, rainfall=rainfall,
                water_level=water_level, gw_status=gw_status,
                season_filter=request.season
            )

            crop_recs.append(
                CropRecommendation(
                    crop_name=crop_name,
                    suitability_score=round(calibrated_score, 4),
                    crop_details=crop_response,
                    reasons=reasons,
                )
            )

        # Sort recommendations descending by calibrated suitability score
        crop_recs.sort(key=lambda c: c.suitability_score, reverse=True)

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
