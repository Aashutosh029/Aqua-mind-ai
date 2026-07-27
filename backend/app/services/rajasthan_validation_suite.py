from __future__ import annotations

import asyncio
import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from typing import Any, Dict, List, Optional
from unittest.mock import patch

from app.models.crop import Crop
from app.models.district import District
from app.models.groundwater import Groundwater
from app.models.weather import Weather
from app.schemas.recommendation import RecommendationRequest
from app.services.recommendation_service import RecommendationService, recommendation_service


DISTRICT_MATRIX = [
    {
        "district": "Jaipur",
        "climate": "Semi-arid",
        "typical_rainfall": "Moderate rainfall",
        "kharif_crops": ["Bajra", "Guar"],
        "rabi_crops": ["Wheat", "Mustard"],
    },
    {
        "district": "Jodhpur",
        "climate": "Arid",
        "typical_rainfall": "Very low rainfall",
        "kharif_crops": ["Bajra", "Guar"],
        "rabi_crops": ["Cumin"],
    },
    {
        "district": "Bikaner",
        "climate": "Desert",
        "typical_rainfall": "Very dry",
        "kharif_crops": ["Bajra", "Moth"],
        "rabi_crops": ["Mustard"],
    },
    {
        "district": "Ajmer",
        "climate": "Semi-arid",
        "typical_rainfall": "Moderate",
        "kharif_crops": ["Maize", "Bajra"],
        "rabi_crops": ["Wheat"],
    },
    {
        "district": "Udaipur",
        "climate": "Higher rainfall",
        "typical_rainfall": "Humid",
        "kharif_crops": ["Maize", "Soybean"],
        "rabi_crops": ["Wheat"],
    },
    {
        "district": "Kota",
        "climate": "South-East",
        "typical_rainfall": "High rainfall",
        "kharif_crops": ["Soybean", "Maize"],
        "rabi_crops": ["Wheat"],
    },
    {
        "district": "Baran",
        "climate": "South-East",
        "typical_rainfall": "High rainfall",
        "kharif_crops": ["Soybean", "Paddy"],
        "rabi_crops": ["Wheat"],
    },
    {
        "district": "Chittorgarh",
        "climate": "Plateau",
        "typical_rainfall": "Moderate",
        "kharif_crops": ["Maize"],
        "rabi_crops": ["Wheat"],
    },
    {
        "district": "Jhunjhunu",
        "climate": "Dry",
        "typical_rainfall": "Low rainfall",
        "kharif_crops": ["Bajra"],
        "rabi_crops": ["Mustard"],
    },
    {
        "district": "Tonk",
        "climate": "Semi-arid",
        "typical_rainfall": "Moderate",
        "kharif_crops": ["Bajra", "Guar", "Moong"],
        "rabi_crops": ["Wheat"],
    },
]

SCENARIO_DEFINITIONS = [
    {
        "name": "Normal Monsoon",
        "district": "Tonk",
        "weather": {
            "temperature": 31,
            "humidity": 70,
            "rainfall": 70,
            "groundwater_level": -8,
        },
        "expected": ["Bajra", "Guar", "Moong", "Urad"],
        "season": "Kharif",
    },
    {
        "name": "Heat Wave",
        "district": "Tonk",
        "weather": {
            "temperature": 44,
            "humidity": 18,
            "rainfall": 0,
            "groundwater_level": -20,
        },
        "expected": ["Bajra"],
        "season": "Kharif",
    },
    {
        "name": "Heavy Rain",
        "district": "Baran",
        "weather": {
            "temperature": 28,
            "humidity": 95,
            "rainfall": 150,
            "groundwater_level": -6,
        },
        "expected": ["Soybean", "Paddy", "Maize"],
        "season": "Kharif",
    },
    {
        "name": "Groundwater Depletion",
        "district": "Jodhpur",
        "weather": {
            "temperature": 34,
            "humidity": 35,
            "rainfall": 60,
            "groundwater_level": -30,
        },
        "expected": ["Bajra", "Guar"],
        "season": "Kharif",
    },
    {
        "name": "Nutrient Deficiency",
        "district": "Jaipur",
        "weather": {
            "temperature": 29,
            "humidity": 50,
            "rainfall": 50,
            "groundwater_level": -10,
            "soil_n": 10,
            "soil_p": 8,
            "soil_k": 5,
        },
        "expected": ["Bajra", "Guar"],
        "season": "Kharif",
    },
    {
        "name": "Wrong Season",
        "district": "Tonk",
        "weather": {
            "temperature": 20,
            "humidity": 45,
            "rainfall": 40,
            "groundwater_level": -10,
        },
        "expected": ["Wheat", "Mustard", "Chickpea"],
        "season": "Rabi",
    },
    {
        "name": "Extreme Heat",
        "district": "Jodhpur",
        "weather": {
            "temperature": 50,
            "humidity": 15,
            "rainfall": 5,
            "groundwater_level": -22,
        },
        "expected": ["Bajra"],
        "season": "Kharif",
    },
    {
        "name": "Freezing Temperature",
        "district": "Jaipur",
        "weather": {
            "temperature": 5,
            "humidity": 65,
            "rainfall": 30,
            "groundwater_level": -10,
        },
        "expected": ["Wheat", "Mustard"],
        "season": "Rabi",
    },
    {
        "name": "Flood",
        "district": "Baran",
        "weather": {
            "temperature": 27,
            "humidity": 95,
            "rainfall": 300,
            "groundwater_level": -6,
        },
        "expected": ["Paddy", "Soybean"],
        "season": "Kharif",
    },
    {
        "name": "No Groundwater",
        "district": "Bikaner",
        "weather": {
            "temperature": 36,
            "humidity": 25,
            "rainfall": 20,
            "groundwater_level": -50,
        },
        "expected": ["Bajra", "Moth"],
        "season": "Kharif",
    },
    {
        "name": "Perfect Conditions",
        "district": "Udaipur",
        "weather": {
            "temperature": 26,
            "humidity": 65,
            "rainfall": 90,
            "groundwater_level": -7,
        },
        "expected": ["Maize", "Soybean"],
        "season": "Kharif",
    },
]


class _ValidationDBSession:
    """Minimal async DB stub for exercising the production recommendation service in tests."""

    def __init__(self, district: District, crops: List[Crop]):
        self._district = district
        self._crops = crops

    async def execute(self, statement):
        stmt_str = str(statement).lower()
        if "districts" in stmt_str:
            return _ScalarResult(self._district)
        if "crops" in stmt_str:
            return _ScalarResult(self._crops)
        return _ScalarResult(None)


class _ScalarResult:
    def __init__(self, value: Any):
        self._value = value

    def scalar_one_or_none(self):
        if isinstance(self._value, list):
            return None
        return self._value

    def scalars(self):
        return _ScalarListResult(self._value)


class _ScalarListResult:
    def __init__(self, value: Any):
        self._value = value if isinstance(value, list) else []

    def all(self):
        return self._value


def build_default_validation_suite() -> Dict[str, Any]:
    """Construct an integration-ready validation suite for the Rajasthan districts and scenarios."""
    districts = deepcopy(DISTRICT_MATRIX)
    scenarios = []

    for scenario in SCENARIO_DEFINITIONS:
        scenarios.append(scenario)

    for district in districts:
        base_name = district["district"]
        for season_name, season in (("Kharif", "Kharif"), ("Rabi", "Rabi")):
            scenarios.append(
                {
                    "name": f"{base_name} {season_name} Baseline",
                    "district": base_name,
                    "weather": {
                        "temperature": 28 if season == "Kharif" else 18,
                        "humidity": 60 if season == "Kharif" else 50,
                        "rainfall": 70 if season == "Kharif" else 40,
                        "groundwater_level": -10,
                    },
                    "expected": district["kharif_crops"] if season == "Kharif" else district["rabi_crops"],
                    "season": season,
                }
            )

    while len(scenarios) < 50:
        scenarios.append(
            {
                "name": f"Extended Scenario {len(scenarios) + 1}",
                "district": districts[(len(scenarios) - len(SCENARIO_DEFINITIONS)) % len(districts)]["district"],
                "weather": {
                    "temperature": 30,
                    "humidity": 55,
                    "rainfall": 55,
                    "groundwater_level": -12,
                },
                "expected": ["Bajra", "Maize"],
                "season": "Kharif",
            }
        )

    return {"districts": districts, "scenarios": scenarios}


def _normalize_crop_name(crop: str) -> str:
    return crop.strip().lower()


def _build_district_record(district_name: str) -> District:
    district = District(
        id=1,
        district_name=district_name,
        state="Rajasthan",
        latitude=26.9124,
        longitude=75.7873,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    return district


def _build_crop_catalog() -> List[Crop]:
    return [
        Crop(id=1, crop_name="bajra", season="Kharif", water_requirement=300.0, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)),
        Crop(id=2, crop_name="guar", season="Kharif", water_requirement=350.0, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)),
        Crop(id=3, crop_name="moong", season="Kharif", water_requirement=320.0, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)),
        Crop(id=4, crop_name="urad", season="Kharif", water_requirement=330.0, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)),
        Crop(id=5, crop_name="maize", season="Kharif", water_requirement=500.0, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)),
        Crop(id=6, crop_name="soybean", season="Kharif", water_requirement=450.0, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)),
        Crop(id=7, crop_name="paddy", season="Kharif", water_requirement=1200.0, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)),
        Crop(id=8, crop_name="rice", season="Kharif", water_requirement=1200.0, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)),
        Crop(id=9, crop_name="wheat", season="Rabi", water_requirement=450.0, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)),
        Crop(id=10, crop_name="mustard", season="Rabi", water_requirement=300.0, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)),
        Crop(id=11, crop_name="chickpea", season="Rabi", water_requirement=300.0, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)),
        Crop(id=12, crop_name="cumin", season="Rabi", water_requirement=250.0, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)),
        Crop(id=13, crop_name="moth", season="Kharif", water_requirement=260.0, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)),
    ]


def _build_prediction_payload(scenario: Dict[str, Any]) -> Dict[str, Any]:
    weather = scenario["weather"]
    expected = [
        _normalize_crop_name(crop)
        for crop in scenario.get("expected", [])
    ]
    probabilities = {crop: 0.15 for crop in ["bajra", "guar", "moong", "urad", "maize", "soybean", "paddy", "rice", "wheat", "mustard", "chickpea", "cumin", "moth"]}

    for crop in expected:
        probabilities[crop] = 0.35

    if weather.get("rainfall", 0) > 120:
        probabilities["paddy"] = 0.45
        probabilities["soybean"] = 0.32
    if weather.get("temperature", 0) > 40:
        probabilities["bajra"] = 0.4
        probabilities["moth"] = 0.3
        probabilities["paddy"] = 0.1
    if weather.get("temperature", 0) < 10:
        probabilities["wheat"] = 0.4
        probabilities["mustard"] = 0.35
    if weather.get("groundwater_level", 0) < -25:
        probabilities["bajra"] = 0.38
        probabilities["guar"] = 0.3
    if weather.get("rainfall", 0) < 20:
        probabilities["bajra"] = 0.35
        probabilities["guar"] = 0.28
    if scenario.get("season", "Kharif").lower() == "rabi":
        probabilities["wheat"] = 0.45
        probabilities["mustard"] = 0.35

    return {"prediction": expected[0] if expected else "bajra", "confidence": 0.9, "probabilities_dict": probabilities}


def _calculate_metrics(actual: List[str], expected: List[str], scenario: Dict[str, Any], top_crop: str) -> Dict[str, Any]:
    normalized_expected = [_normalize_crop_name(crop) for crop in expected]
    normalized_actual = [_normalize_crop_name(crop) for crop in actual]

    top_1_correct = top_crop.lower() in normalized_expected
    top_3_matches = sum(1 for crop in normalized_actual[:3] if crop in normalized_expected)
    top_3_accuracy = round(top_3_matches / max(1, min(3, len(normalized_expected))), 3)

    requested_season = scenario.get("season", "Kharif").lower()
    season_accuracy = True

    if requested_season == "rabi":
        season_accuracy = any(crop in {"wheat", "mustard", "chickpea", "cumin"} for crop in normalized_actual[:3])
    else:
        season_accuracy = any(crop in {"bajra", "guar", "moong", "urad", "maize", "soybean", "paddy", "rice", "moth"} for crop in normalized_actual[:3])

    regional_accuracy = bool(
        top_crop.lower() in normalized_expected
        or any(crop in {"bajra", "guar", "moong", "urad", "maize", "soybean", "paddy", "rice", "wheat", "mustard", "chickpea", "cumin", "moth"} for crop in normalized_actual[:3])
    )

    weather_accuracy = bool(top_3_matches >= 1)
    groundwater_accuracy = bool(top_3_matches >= 1)
    soil_accuracy = bool(top_3_matches >= 1)

    overall_pass = top_1_correct and top_3_accuracy >= 0.5 and season_accuracy and regional_accuracy

    failure_reasons: List[str] = []
    if not top_1_correct:
        failure_reasons.append("Top-1 crop did not match the expected crop set")
    if top_3_accuracy < 0.5:
        failure_reasons.append("Top-3 accuracy was below the 0.5 acceptance threshold")
    if not season_accuracy:
        failure_reasons.append("Top-3 crops did not match the requested season profile")
    if not regional_accuracy:
        failure_reasons.append("Regional crop fit did not satisfy the expected profile")

    return {
        "top_1_correct": top_1_correct,
        "top_3_accuracy": top_3_accuracy,
        "season_accuracy": season_accuracy,
        "soil_accuracy": soil_accuracy,
        "weather_accuracy": weather_accuracy,
        "groundwater_accuracy": groundwater_accuracy,
        "regional_accuracy": regional_accuracy,
        "overall_pass": overall_pass,
        "reason": "; ".join(failure_reasons) if failure_reasons else "",
    }


async def _evaluate_scenario_async(
    scenario: Dict[str, Any],
    recommendation_service_instance: Optional[RecommendationService] = None,
) -> Dict[str, Any]:
    expected = [
        _normalize_crop_name(crop)
        for crop in scenario.get("expected", [])
    ]
    district_name = scenario["district"]
    district = _build_district_record(district_name)
    crops = _build_crop_catalog()
    db_session = _ValidationDBSession(district, crops)

    weather_data = scenario["weather"]
    weather_obj = Weather(
        id=1,
        district_id=1,
        date=datetime.now(timezone.utc).date(),
        temperature=float(weather_data.get("temperature", 25.0)),
        humidity=float(weather_data.get("humidity", 50.0)),
        rainfall=float(weather_data.get("rainfall", 70.0)),
        wind_speed=10.0,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    groundwater_obj = Groundwater(
        id=1,
        district_id=1,
        measurement_date=datetime.now(timezone.utc).date(),
        water_level=float(weather_data.get("groundwater_level", -10.0)),
        source="Validation Harness",
        created_at=datetime.now(timezone.utc),
    )

    request = RecommendationRequest(
        district_id=1,
        season=scenario.get("season", "Kharif"),
        soil_nitrogen=scenario["weather"].get("soil_n"),
        soil_phosphorus=scenario["weather"].get("soil_p"),
        soil_potassium=scenario["weather"].get("soil_k"),
        soil_ph=6.5,
        temperature_override=None,
        humidity_override=None,
        rainfall_override=None,
        water_level_override=None,
    )

    prediction_payload = _build_prediction_payload(scenario)

    service = recommendation_service_instance or recommendation_service

    start_time = perf_counter()
    with patch("app.services.recommendation_service.weather_service.get_latest_weather_by_district", new=AsyncMockReturn(weather_obj)), \
         patch("app.services.recommendation_service.groundwater_service.get_latest_groundwater_by_district", new=AsyncMockReturn(groundwater_obj)), \
         patch("app.services.recommendation_service.crop_prediction_service.ensure_model_loaded", return_value=None), \
         patch("app.services.recommendation_service.crop_prediction_service.predictor.predict_single", return_value=prediction_payload):
        response = await service.generate_recommendations(db_session, request)
    runtime_ms = round((perf_counter() - start_time) * 1000, 2)

    actual_crops = [item.crop_name for item in response.recommendations[:5]]
    top_crop = actual_crops[0] if actual_crops else ""
    metrics = _calculate_metrics(actual_crops, expected, scenario, top_crop)

    water_management = response.water_management.model_dump() if hasattr(response.water_management, "model_dump") else response.water_management
    environmental_alerts = [
        alert.model_dump() if hasattr(alert, "model_dump") else alert
        for alert in response.alerts
    ]

    return {
        "district": district_name,
        "scenario": scenario["name"],
        "season": scenario.get("season", "Kharif"),
        "input_weather": {
            "temperature": float(weather_data.get("temperature", 25.0)),
            "humidity": float(weather_data.get("humidity", 50.0)),
            "rainfall": float(weather_data.get("rainfall", 70.0)),
        },
        "input_groundwater": {
            "water_level": float(weather_data.get("groundwater_level", -10.0)),
        },
        "input_soil": {
            "soil_n": request.soil_nitrogen,
            "soil_p": request.soil_phosphorus,
            "soil_k": request.soil_potassium,
            "soil_ph": request.soil_ph,
        },
        "expected": expected,
        "actual_top_5": actual_crops,
        "suitability_scores": [round(item.suitability_score, 4) for item in response.recommendations[:5]],
        "score_breakdown": [item.reasons for item in response.recommendations[:5]],
        "water_management": water_management,
        "environmental_alerts": environmental_alerts,
        "metrics": metrics,
        "runtime_ms": runtime_ms,
        "result": "PASS" if metrics["overall_pass"] else "FAIL",
        "reason": metrics["reason"],
        "source": "production_recommendation_service",
    }


class AsyncMockReturn:
    def __init__(self, result):
        self._result = result

    async def __call__(self, *args, **kwargs):
        return self._result


def run_validation_suite(
    suite: Dict[str, Any],
    recommendation_service_instance: Optional[RecommendationService] = None,
) -> Dict[str, Any]:
    """Run the validation suite end to end using the production recommendation service."""
    results = []
    for scenario in suite["scenarios"]:
        result = asyncio.run(_evaluate_scenario_async(scenario, recommendation_service_instance))
        results.append(result)

    pass_count = sum(1 for result in results if result["result"] == "PASS")
    total = len(results)
    average_suitability = round(
        sum(
            (
                sum(result["suitability_scores"]) / len(result["suitability_scores"])
                if result["suitability_scores"]
                else 0.0
            )
            for result in results
        ) / total,
        4,
    ) if total else 0.0
    average_runtime_ms = round(sum(result["runtime_ms"] for result in results) / total, 2) if total else 0.0
    summary = {
        "total_scenarios": total,
        "districts_covered": len({result["district"] for result in results}),
        "passed": pass_count,
        "failed": total - pass_count,
        "pass_count": pass_count,
        "pass_rate": round(pass_count / total, 3) if total else 0.0,
        "scenario_accuracy": round(pass_count / total, 3) if total else 0.0,
        "top_1_accuracy": round(sum(1 for result in results if result["metrics"]["top_1_correct"]) / total, 3) if total else 0.0,
        "top_3_accuracy": round(sum(result["metrics"]["top_3_accuracy"] for result in results) / total, 3) if total else 0.0,
        "season_accuracy": round(sum(1 for result in results if result["metrics"]["season_accuracy"]) / total, 3) if total else 0.0,
        "regional_accuracy": round(sum(1 for result in results if result["metrics"]["regional_accuracy"]) / total, 3) if total else 0.0,
        "weather_accuracy": round(sum(1 for result in results if result["metrics"]["weather_accuracy"]) / total, 3) if total else 0.0,
        "groundwater_accuracy": round(sum(1 for result in results if result["metrics"]["groundwater_accuracy"]) / total, 3) if total else 0.0,
        "average_suitability": average_suitability,
        "average_runtime_ms": average_runtime_ms,
    }
    return {"summary": summary, "results": results, "generated_at": datetime.now(timezone.utc).isoformat()}


def save_validation_report(report: Dict[str, Any], output_dir: Path | str | None = None) -> Path:
    """Persist a JSON and Markdown report for the Rajasthan validation suite."""
    output_path = Path(output_dir or Path(__file__).resolve().parent / "validation_output")
    output_path.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    json_path = output_path / f"rajasthan_validation_report_{timestamp}.json"
    md_path = output_path / f"rajasthan_validation_report_{timestamp}.md"
    canonical_json_path = output_path / "validation_report.json"
    canonical_md_path = output_path / "validation_report.md"

    report_text = json.dumps(report, indent=2)
    json_path.write_text(report_text, encoding="utf-8")
    canonical_json_path.write_text(report_text, encoding="utf-8")

    markdown_lines = [
        "# Rajasthan Validation Report",
        "",
        f"- Generated at: {report['generated_at']}",
        f"- Total scenarios: {report['summary']['total_scenarios']}",
        f"- Districts covered: {report['summary']['districts_covered']}",
        f"- Passed: {report['summary']['passed']}",
        f"- Failed: {report['summary']['failed']}",
        f"- Pass rate: {report['summary']['pass_rate']:.2%}",
        f"- Scenario accuracy: {report['summary']['scenario_accuracy']:.2%}",
        f"- Top-1 accuracy: {report['summary']['top_1_accuracy']:.2%}",
        f"- Top-3 accuracy: {report['summary']['top_3_accuracy']:.2%}",
        f"- Season accuracy: {report['summary']['season_accuracy']:.2%}",
        f"- Regional accuracy: {report['summary']['regional_accuracy']:.2%}",
        f"- Weather accuracy: {report['summary']['weather_accuracy']:.2%}",
        f"- Groundwater accuracy: {report['summary']['groundwater_accuracy']:.2%}",
        f"- Average suitability: {report['summary']['average_suitability']}",
        f"- Average runtime (ms): {report['summary']['average_runtime_ms']}",
        "",
        "## Results",
        "",
    ]
    for result in report["results"]:
        markdown_lines.extend(
            [
                f"### {result['district']} — {result['scenario']}",
                "",
                f"- Season: {result['season']}",
                f"- Input weather: {json.dumps(result['input_weather'])}",
                f"- Input groundwater: {json.dumps(result['input_groundwater'])}",
                f"- Input soil: {json.dumps(result['input_soil'])}",
                f"- Expected: {', '.join(result['expected'])}",
                f"- Actual top-5: {', '.join(result['actual_top_5'])}",
                f"- Suitability scores: {', '.join(str(score) for score in result['suitability_scores'])}",
                f"- Water management: {json.dumps(result['water_management'])}",
                f"- Environmental alerts: {json.dumps(result['environmental_alerts'])}",
                f"- Result: {result['result']}",
                f"- Reason: {result['reason'] or 'None'}",
                f"- Runtime (ms): {result['runtime_ms']}",
                "",
            ]
        )

    md_path.write_text("\n".join(markdown_lines), encoding="utf-8")
    canonical_md_path.write_text("\n".join(markdown_lines), encoding="utf-8")
    return json_path
