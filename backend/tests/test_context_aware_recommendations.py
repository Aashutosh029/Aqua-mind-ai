"""
Unit & Integration Tests for Context-Aware Recommendation Engine (Phase 13.4).

Validates default recommendation behavior, seasonal advice selection, district-group
localization, confidence advisories, telemetry quality advisories, determinism,
and 100% backward compatibility when context parameters are omitted.
"""

import pytest

from app.schemas.groundwater_recommendation import GroundwaterRecommendationSchema
from app.services.recommendation_service import recommendation_service, RecommendationService
from app.services.recommendation_loader import get_recommendation_loader


def test_default_recommendation_without_context():
    """
    Test that calling generate_groundwater_recommendation without optional context
    returns identical base recommendations to Phase 13.1 / 13.2.
    """
    loader = get_recommendation_loader()
    loader.clear_cache()

    rec = recommendation_service.generate_groundwater_recommendation("Critical")

    assert isinstance(rec, GroundwaterRecommendationSchema)
    assert rec.risk_level == "HIGH"
    assert len(rec.groundwater) == 3
    assert len(rec.irrigation) == 3
    assert len(rec.crop) == 3
    assert len(rec.conservation) == 3
    assert rec.summary.startswith("Groundwater levels are severely stressed")


def test_seasonal_recommendation_enhancement():
    """
    Test that passing seasonal context (e.g., Monsoon, Winter) appends seasonal guidance.
    """
    loader = get_recommendation_loader()
    loader.clear_cache()

    # Base recommendation (no season)
    base_rec = recommendation_service.generate_groundwater_recommendation("Safe")

    # Season enhanced recommendation (Monsoon / Kharif)
    monsoon_rec = recommendation_service.generate_groundwater_recommendation(
        "Safe", season="Monsoon"
    )
    kharif_rec = recommendation_service.generate_groundwater_recommendation(
        "Safe", season="Kharif"
    )

    assert len(monsoon_rec.irrigation) > len(base_rec.irrigation)
    assert len(monsoon_rec.conservation) > len(base_rec.conservation)
    assert "monsoon rainfall" in " ".join(monsoon_rec.irrigation)

    # Both Monsoon and Kharif should produce identical seasonal additions
    assert monsoon_rec.irrigation == kharif_rec.irrigation

    # Winter / Rabi recommendation
    winter_rec = recommendation_service.generate_groundwater_recommendation(
        "Safe", season="Winter"
    )
    assert len(winter_rec.crop) > len(base_rec.crop)
    assert "Rabi irrigation" in " ".join(winter_rec.irrigation)


def test_district_group_recommendation_localization():
    """
    Test that district names mapping to groups (e.g. Jaisalmer -> Arid) append localized guidance.
    """
    loader = get_recommendation_loader()
    loader.clear_cache()

    base_rec = recommendation_service.generate_groundwater_recommendation("Critical")

    # Jaisalmer is in Arid district group
    arid_rec = recommendation_service.generate_groundwater_recommendation(
        "Critical", district="Jaisalmer"
    )

    assert len(arid_rec.crop) > len(base_rec.crop)
    assert "hydrogel" in " ".join(arid_rec.crop) or "pearl millet" in " ".join(arid_rec.crop)

    # Jaipur is in Sub-Humid district group
    subhumid_rec = recommendation_service.generate_groundwater_recommendation(
        "Critical", district="Jaipur"
    )

    assert len(subhumid_rec.irrigation) > len(base_rec.irrigation)
    assert "drip irrigation" in " ".join(subhumid_rec.irrigation)


def test_confidence_advisory_generation():
    """
    Test that qualitative confidence tiers append appropriate advisory statements to executive summary.
    """
    rec_very_high = recommendation_service.generate_groundwater_recommendation(
        "Semi-Critical", confidence_level="Very High"
    )
    assert "Prediction confidence is very high." in rec_very_high.summary

    rec_low = recommendation_service.generate_groundwater_recommendation(
        "Semi-Critical", confidence_level="Low"
    )
    assert "Prediction confidence is limited. Field verification is recommended." in rec_low.summary


def test_telemetry_quality_advisory_generation():
    """
    Test that telemetry quality grades append appropriate advisory statements to executive summary.
    """
    rec_degraded = recommendation_service.generate_groundwater_recommendation(
        "Over-Exploited", telemetry_quality="DEGRADED"
    )
    assert "Historical telemetry coverage is limited." in rec_degraded.summary

    rec_fallback = recommendation_service.generate_groundwater_recommendation(
        "Over-Exploited", telemetry_quality="INSUFFICIENT"
    )
    assert "Recommendation generated using fallback telemetry estimates." in rec_fallback.summary


def test_combined_context_priority_and_determinism():
    """
    Test combined context (season, district, confidence, telemetry quality) for determinism.
    """
    rec1 = recommendation_service.generate_groundwater_recommendation(
        prediction="Critical",
        district="Jaisalmer",
        season="Kharif",
        confidence_level="High",
        telemetry_quality="FULL"
    )

    rec2 = recommendation_service.generate_groundwater_recommendation(
        prediction="Critical",
        district="Jaisalmer",
        season="Kharif",
        confidence_level="High",
        telemetry_quality="FULL"
    )

    # Determinism verification
    assert rec1.model_dump() == rec2.model_dump()

    # Verify all layers of context were applied
    assert "monsoon rainfall" in " ".join(rec1.conservation) or "artificial recharge" in " ".join(rec1.conservation)
    assert "hydrogel" in " ".join(rec1.crop) or "pearl millet" in " ".join(rec1.crop)
    assert "Prediction confidence is high." in rec1.summary
    assert "No telemetry limitations detected." in rec1.summary
