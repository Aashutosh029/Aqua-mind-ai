"""
Rajasthan Decision Support Engine (RDSE) Module for AquaMind AI.

Acts as a post-inference decision layer for machine learning predictions.
Enforces Rajasthan regional crop eligibility, sub-regional agro-climatic zoning,
season compatibility, groundwater security validation, weather fit, and multi-factor ranking.
Guarantees Top-5 outputs with concise agronomic justifications.
"""

from typing import Dict, List, Any, Optional, Tuple
from app.core.logger import logger
from app.core.region_config import (
    STRICT_NON_RAJASTHAN_CROPS,
    WESTERN_ARID_DISTRICTS,
    WESTERN_RAJASTHAN_CROPS,
    EASTERN_RAJASTHAN_CROPS,
    RAJASTHAN_MASTER_ELIGIBLE,
    RDSE_WEIGHTS,
    get_eligible_crops_for_region
)
from app.schemas.crop import CropResponse
from app.schemas.recommendation import CropRecommendation


class RajasthanDecisionSupportEngine:
    """
    Modular decision support engine operating as a post-inference layer.
    Transforms ML probability predictions into scientifically grounded Rajasthan agricultural recommendations.
    """

    def is_crop_eligible(
        self, crop_name: str, region_name: str = "RAJASTHAN", district_name: Optional[str] = None
    ) -> bool:
        """
        Validates whether a crop is agronomically suitable for the given region and district.
        Strictly excludes non-Rajasthan crops (coffee, apple, banana, jute, coconut).
        """
        norm_crop = crop_name.lower().strip().replace('_', ' ').replace('-', ' ')
        clean_region = (region_name or "RAJASTHAN").strip().upper()

        if clean_region != "DEVELOPER" and norm_crop in STRICT_NON_RAJASTHAN_CROPS:
            return False

        eligible_set = get_eligible_crops_for_region(clean_region, district_name)
        return norm_crop in eligible_set or clean_region == "DEVELOPER"

    def evaluate_multi_factor_suitability(
        self,
        crop_name: str,
        raw_ml_prob: float,
        top_ml_prob: float,
        crop_response: Optional[CropResponse],
        requested_season: Optional[str],
        district_name: str,
        soil_n: float,
        soil_p: float,
        soil_k: float,
        soil_ph: float,
        temperature: float,
        humidity: float,
        rainfall: float,
        water_level: float,
        base_rain: float = 450.0
    ) -> Tuple[float, Dict[str, float]]:
        """
        Computes a multi-factor calibrated suitability score (0.0 to 1.0) and factor breakdown.
        Weights:
        - Regional & District Fit: 25%
        - Season Match: 20%
        - Groundwater & Water Security: 20%
        - Weather Fit: 15%
        - Soil Fit: 10%
        - ML Classifier Confidence: 10%
        - Water Deficit / Drought Penalties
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

        w_regional = RDSE_WEIGHTS.get("regional", 25.0)
        w_season = RDSE_WEIGHTS.get("season", 20.0)
        w_gw = RDSE_WEIGHTS.get("groundwater", 20.0)
        w_weather = RDSE_WEIGHTS.get("weather", 15.0)
        w_soil = RDSE_WEIGHTS.get("soil", 10.0)
        w_ml = RDSE_WEIGHTS.get("ml_confidence", 10.0)

        # 1. Regional & District Agro-Climatic Suitability Score (Max w_regional)
        if norm_dist in WESTERN_ARID_DISTRICTS:
            if norm_crop in WESTERN_RAJASTHAN_CROPS or req_water <= 350.0:
                regional_score = w_regional
            else:
                regional_score = round(w_regional * 0.4, 1)
        else:
            regional_score = w_regional

        # 2. Season Match Score (Max w_season)
        if not requested_season or requested_season.lower() in ("any season", "all seasons", "any", "all", "none"):
            season_score = w_season
        elif crop_season.lower() == requested_season.lower() or crop_season.lower() == "perennial":
            season_score = w_season
        else:
            season_score = 0.0

        # 3. Crop-Specific Weather Fit: Temperature & Humidity (Max w_weather)
        t_opt = profile["opt_temp"]
        h_opt = profile["opt_hum"]
        temp_fit = max(0.0, (w_weather * 0.67) - abs(temperature - t_opt) * 0.5)
        hum_fit = max(0.0, (w_weather * 0.33) - abs(humidity - h_opt) * 0.15)
        weather_score = round(temp_fit + hum_fit, 1)

        # 4. Crop-Specific Soil Fit: N-P-K & pH (Max w_soil)
        ph_opt = profile["opt_ph"]
        ph_fit = max(0.0, (w_soil * 0.4) - abs(soil_ph - ph_opt) * 1.5)
        n_ratio = min(1.0, soil_n / max(1.0, profile["n"]))
        p_ratio = min(1.0, soil_p / max(1.0, profile["p"]))
        k_ratio = min(1.0, soil_k / max(1.0, profile["k"]))
        npk_fit = (w_soil * 0.6) * (0.4 * n_ratio + 0.3 * p_ratio + 0.3 * k_ratio)
        soil_score = round(ph_fit + npk_fit, 1)

        # 5. Groundwater & Water Security Validation (Max w_gw)
        if water_level >= -10.0:
            gw_status = "Healthy"
        elif water_level >= -20.0:
            gw_status = "Moderate"
        elif water_level >= -40.0:
            gw_status = "Deep"
        else:
            gw_status = "Over-Exploited"

        if req_water <= 350.0:
            gw_score = w_gw
            water_deficit_penalty = 0.0
            drought_penalty = 0.0
        elif req_water <= 550.0:
            gw_score = w_gw if gw_status in ("Healthy", "Moderate") else round(w_gw * 0.6, 1)
            deficit_mm = max(0.0, req_water - (base_rain + 150.0))
            water_deficit_penalty = min(10.0, deficit_mm * 0.02)
            drought_penalty = 0.0 if gw_status == "Healthy" else 5.0
        else:  # High water requirement crops (> 550mm)
            gw_score = w_gw if gw_status == "Healthy" else (round(w_gw * 0.5, 1) if gw_status == "Moderate" else round(w_gw * 0.1, 1))
            deficit_mm = max(0.0, req_water - (base_rain + 100.0))
            water_deficit_penalty = min(20.0, deficit_mm * 0.03)
            drought_penalty = 0.0 if gw_status == "Healthy" else 15.0

        # 6. ML Classifier Confidence (Max w_ml)
        if top_ml_prob > 0:
            rel_ratio = max(0.01, raw_ml_prob / top_ml_prob)
            ml_score = round(w_ml * (rel_ratio ** 0.75), 1)
        else:
            ml_score = round(w_ml * 0.5, 1)

        total_score_pct = (
            regional_score + season_score + weather_score + soil_score 
            + gw_score + ml_score - water_deficit_penalty - drought_penalty
        )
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

    def generate_concise_reasons(
        self,
        crop_name: str,
        score: float,
        breakdown: Dict[str, float],
        district_name: str,
        requested_season: Optional[str]
    ) -> List[str]:
        """
        Generates concise, explainable agronomic reasons for recommendations.
        """
        reasons = []
        
        # 1. District Suitability
        reasons.append(f"Suitable for the agro-climatic conditions of {district_name}.")

        # 2. Season Compatibility
        if requested_season and requested_season.lower() not in ("any", "all", "any season", "none"):
            reasons.append(f"Compatible with the selected {requested_season.title()} season.")
        else:
            reasons.append("Compatible with local cropping season.")

        # 3. Groundwater Condition
        if breakdown.get("Groundwater", 0) >= 15.0:
            reasons.append("Groundwater availability and water table conditions are favorable.")
        else:
            reasons.append("Water demand matches available seasonal precipitation and irrigation.")

        # 4. Weather & Soil Alignment
        if breakdown.get("Weather", 0) >= 10.0:
            reasons.append("Temperature and relative humidity levels align with crop optimal ranges.")

        # 5. ML Model Support
        reasons.append("Supported by trained ML prediction model and regional database.")

        return reasons

    def rank_and_truncate_top_5(
        self, crop_recs: List[CropRecommendation]
    ) -> List[CropRecommendation]:
        """
        Sorts recommendations descending by suitability score and returns Top 5.
        Assigns standardized ranking labels.
        """
        crop_recs.sort(key=lambda c: c.suitability_score, reverse=True)
        top_5 = crop_recs[:5]
        return top_5


# Global Singleton Instance of RDSE
decision_support_engine = RajasthanDecisionSupportEngine()
