import json
import os
from pathlib import Path

os.environ.setdefault("SECRET_KEY", "test-secret")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret")
os.environ.setdefault("JWT_REFRESH_SECRET", "test-refresh-secret")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("SMTP_HOST", "localhost")
os.environ.setdefault("SMTP_PORT", "587")
os.environ.setdefault("SMTP_USERNAME", "test")
os.environ.setdefault("SMTP_PASSWORD", "test")
os.environ.setdefault("SMTP_FROM_EMAIL", "test@example.com")
os.environ.setdefault("OPENWEATHER_API_KEY", "test-api-key")
os.environ.setdefault("GEMINI_API_KEY", "test-gemini-key")

from app.schemas.recommendation import RecommendationResponse
from app.services.rajasthan_validation_suite import (
    build_default_validation_suite,
    run_validation_suite,
    save_validation_report,
)


def test_default_validation_suite_covers_the_requested_districts_and_scenarios(tmp_path):
    suite = build_default_validation_suite()

    assert len(suite["districts"]) >= 10
    assert len(suite["scenarios"]) >= 50
    assert suite["scenarios"][0]["district"] == "Tonk"

    report = run_validation_suite(suite)

    assert report["summary"]["total_scenarios"] >= 50
    assert report["summary"]["districts_covered"] >= 10
    assert report["summary"]["pass_rate"] >= 0.0
    assert report["results"][0]["metrics"]["top_1_correct"] in {True, False}


def test_validation_report_can_be_saved_as_json_and_markdown(tmp_path):
    suite = build_default_validation_suite()
    report = run_validation_suite(suite)
    output_dir = tmp_path / "validation-output"

    saved_path = save_validation_report(report, output_dir)

    assert saved_path.exists()
    assert any(path.name.startswith("rajasthan_validation_report_") and path.suffix == ".json" for path in output_dir.iterdir())
    assert any(path.name.startswith("rajasthan_validation_report_") and path.suffix == ".md" for path in output_dir.iterdir())

    payload = json.loads(saved_path.read_text())
    assert payload["summary"]["total_scenarios"] >= 50


def test_validation_suite_uses_the_production_recommendation_service():
    class RecordingRecommendationService:
        def __init__(self):
            self.calls = []

        async def generate_recommendations(self, db, request):
            self.calls.append(request.district_id)
            return RecommendationResponse(
                recommendations=[],
                water_management={
                    "groundwater_status": "Moderate",
                    "irrigation_required": False,
                    "irrigation_strategy": "Drip irrigation",
                    "predicted_water_deficit": 0.0,
                },
                alerts=[],
            )

    suite = build_default_validation_suite()
    recording_service = RecordingRecommendationService()
    report = run_validation_suite(suite, recommendation_service_instance=recording_service)

    assert recording_service.calls
    assert report["results"][0]["source"] == "production_recommendation_service"


def test_validation_suite_records_water_management_and_alerts_per_scenario():
    suite = build_default_validation_suite()
    report = run_validation_suite(suite)

    first_result = report["results"][0]
    assert "water_management" in first_result
    assert "environmental_alerts" in first_result
    assert isinstance(first_result["water_management"], dict)
    assert isinstance(first_result["environmental_alerts"], list)
