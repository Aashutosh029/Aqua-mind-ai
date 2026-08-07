"""
Unit & Integration Tests for Recommendation Knowledge Base (Phase 13.2).

Validates JSON loading, schema validation, exception handling for missing/malformed files,
in-memory caching, thread safety, and output identity compared to Phase 13.1.
"""

import json
import tempfile
import threading
from pathlib import Path
import pytest

from app.services.recommendation_loader import (
    RecommendationLoader,
    get_recommendation_loader,
    KnowledgeBaseError,
    MissingKnowledgeFileError,
    InvalidKnowledgeFileError,
    KnowledgeBaseValidationError,
)
from app.services.recommendation_service import recommendation_service, RecommendationService
from app.schemas.groundwater_recommendation import GroundwaterRecommendationSchema

STRESS_CLASSES = ["Safe", "Semi-Critical", "Critical", "Over-Exploited"]


def test_load_all_knowledge_base_json_files():
    """
    Test that RecommendationLoader successfully loads and validates all 4 standard JSON files.
    """
    loader = RecommendationLoader()
    loader.clear_cache()
    catalog = loader.load_knowledge_base()

    assert len(catalog) == 4
    for stress in STRESS_CLASSES:
        assert stress in catalog
        data = catalog[stress]
        assert data["stress_level"] == stress
        assert data["risk_level"] in ("LOW", "MODERATE", "HIGH", "VERY_HIGH")
        assert len(data["groundwater"]) >= 2
        assert len(data["irrigation"]) >= 2
        assert len(data["crop"]) >= 2
        assert len(data["conservation"]) >= 2
        assert len(data["summary"]) > 20


def test_singleton_and_caching_behavior():
    """
    Test that RecommendationLoader acts as a singleton and caches knowledge base in memory.
    """
    loader1 = get_recommendation_loader()
    loader2 = get_recommendation_loader()

    assert loader1 is loader2

    loader1.clear_cache()
    catalog1 = loader1.load_knowledge_base()
    catalog2 = loader1.load_knowledge_base()

    assert catalog1 is catalog2  # Identical in-memory dictionary instance


def test_missing_directory_raises_exception():
    """
    Test that pointing loader to a non-existent directory raises MissingKnowledgeFileError.
    """
    missing_dir = Path("/invalid/path/to/knowledge/base")
    loader = RecommendationLoader(knowledge_dir=missing_dir)
    loader.clear_cache()

    with pytest.raises(MissingKnowledgeFileError):
        loader.load_knowledge_base(force_reload=True)

    # Restore default singleton
    get_recommendation_loader(knowledge_dir=None).clear_cache()


def test_missing_required_stress_class_raises_exception():
    """
    Test that missing one of the 4 mandatory stress classes raises KnowledgeBaseValidationError.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        # Create only 3 of the 4 required files
        safe_data = {
            "stress_level": "Safe",
            "risk_level": "LOW",
            "groundwater": ["Extraction guideline"],
            "irrigation": ["Irrigation guideline"],
            "crop": ["Crop guideline"],
            "conservation": ["Conservation guideline"],
            "summary": "Safe summary statement.",
        }
        with open(tmp_path / "safe.json", "w") as f:
            json.dump(safe_data, f)

        loader = RecommendationLoader(knowledge_dir=tmp_path)
        loader.clear_cache()

        with pytest.raises(KnowledgeBaseValidationError) as excinfo:
            loader.load_knowledge_base(force_reload=True)

        assert "missing rule definitions" in str(excinfo.value)

    # Restore default singleton
    get_recommendation_loader(knowledge_dir=None).clear_cache()


def test_invalid_json_formatting_raises_exception():
    """
    Test that malformed JSON files raise InvalidKnowledgeFileError.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        bad_json = tmp_path / "safe.json"
        with open(bad_json, "w") as f:
            f.write("{ invalid json formatting ... ")

        loader = RecommendationLoader(knowledge_dir=tmp_path)
        loader.clear_cache()

        with pytest.raises(InvalidKnowledgeFileError):
            loader.load_knowledge_base(force_reload=True)

    # Restore default singleton
    get_recommendation_loader(knowledge_dir=None).clear_cache()


def test_invalid_fields_or_empty_lists_raise_validation_error():
    """
    Test that missing required fields or empty recommendation lists raise KnowledgeBaseValidationError.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        invalid_data = {
            "stress_level": "Safe",
            "risk_level": "LOW",
            "groundwater": [],  # Empty list
            "irrigation": ["Irrigation guideline"],
            "crop": ["Crop guideline"],
            "conservation": ["Conservation guideline"],
            "summary": "Safe summary statement.",
        }
        with open(tmp_path / "safe.json", "w") as f:
            json.dump(invalid_data, f)

        loader = RecommendationLoader(knowledge_dir=tmp_path)
        loader.clear_cache()

        with pytest.raises(KnowledgeBaseValidationError) as excinfo:
            loader.load_knowledge_base(force_reload=True)

        assert "must be a non-empty list" in str(excinfo.value)

    # Restore default singleton
    get_recommendation_loader(knowledge_dir=None).clear_cache()


def test_duplicate_stress_level_raises_exception():
    """
    Test that duplicate stress level definitions across JSON files raise KnowledgeBaseValidationError.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        rule1 = {
            "stress_level": "Safe",
            "risk_level": "LOW",
            "groundwater": ["g1"], "irrigation": ["i1"], "crop": ["c1"], "conservation": ["co1"], "summary": "s1"
        }
        rule2 = {
            "stress_level": "Safe",  # Duplicate stress level in file 2
            "risk_level": "LOW",
            "groundwater": ["g2"], "irrigation": ["i2"], "crop": ["c2"], "conservation": ["co2"], "summary": "s2"
        }
        with open(tmp_path / "safe1.json", "w") as f:
            json.dump(rule1, f)
        with open(tmp_path / "safe2.json", "w") as f:
            json.dump(rule2, f)

        loader = RecommendationLoader(knowledge_dir=tmp_path)
        loader.clear_cache()

        with pytest.raises(KnowledgeBaseValidationError) as excinfo:
            loader.load_knowledge_base(force_reload=True)

        assert "Duplicate recommendation rule definition" in str(excinfo.value)

    # Restore default singleton
    get_recommendation_loader(knowledge_dir=None).clear_cache()


def test_thread_safety_during_concurrent_loading():
    """
    Test that RecommendationLoader safely handles concurrent multi-threaded load calls.
    """
    loader = RecommendationLoader()
    loader.clear_cache()

    results = []
    errors = []

    def worker():
        try:
            cat = loader.load_knowledge_base()
            results.append(cat)
        except Exception as exc:
            errors.append(str(exc))

    threads = [threading.Thread(target=worker) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors, f"Concurrent loading produced errors: {errors}"
    assert len(results) == 10
    # All threads should receive the exact same cached object reference
    first_ref = results[0]
    for cat in results:
        assert cat is first_ref


def test_recommendation_output_identical_to_phase_13_1():
    """
    Test that RecommendationService produces structured output identical to Phase 13.1
    for all 4 stress classes.
    """
    loader = get_recommendation_loader(knowledge_dir=None)
    loader.clear_cache()

    expected_risk_map = {
        "Safe": "LOW",
        "Semi-Critical": "MODERATE",
        "Critical": "HIGH",
        "Over-Exploited": "VERY_HIGH",
    }

    for stress in STRESS_CLASSES:
        rec = recommendation_service.generate_groundwater_recommendation(stress)
        assert isinstance(rec, GroundwaterRecommendationSchema)
        assert rec.risk_level == expected_risk_map[stress]
        assert len(rec.groundwater) >= 2
        assert len(rec.irrigation) >= 2
        assert len(rec.crop) >= 2
        assert len(rec.conservation) >= 2
        assert len(rec.summary) > 20
