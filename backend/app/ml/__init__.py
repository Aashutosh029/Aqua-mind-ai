"""
Machine Learning Package for AquaMind AI.

This package contains the core modules for machine learning workflows,
including data preprocessing, model training, prediction, evaluation,
and utilities.

Production Groundwater Stress Model (v1.0)
──────────────────────────────────────────
The ``groundwater_stress_loader`` module provides a thread-safe singleton
loader for the approved AquaMind_GW_Model_v1.0 artifacts.  Access it via
``get_gw_stress_loader()``.
"""

from .config import MODEL_DIR, RANDOM_STATE, TEST_SIZE, MODEL_FILENAME
from .preprocessing import DataPreprocessor
from .trainer import ModelTrainer
from .predictor import CropPredictor
from .evaluator import ModelEvaluator
from .model_loader import ModelLoader

# Production GW stress model — Phase 9.2, 9.3 & 9.4
from .exceptions import (
    ArtifactValidationError,
    FeatureReconstructionError,
    FeatureSchemaMismatchError,
    FeatureValidationError,
    HistoricalContextUnavailableError,
    ModelLoadError,
    ModelNotReadyError,
    PredictionError,
)
from .groundwater_stress_loader import (
    GroundwaterStressModelLoader,
    get_loader as get_gw_stress_loader,
)
from .prediction_service import (
    GroundwaterPredictionService,
    get_prediction_service as get_gw_prediction_service,
)

from .historical_telemetry_service import (
    HistoricalTelemetryService,
    TelemetryResult,
    TelemetryFeatures,
    HistoryQualityReport,
    FallbackMetadata,
    HistorySummary,
    get_historical_telemetry_service,
)

__all__ = [
    # Legacy
    "MODEL_DIR",
    "RANDOM_STATE",
    "TEST_SIZE",
    "MODEL_FILENAME",
    "DataPreprocessor",
    "ModelTrainer",
    "CropPredictor",
    "ModelEvaluator",
    "ModelLoader",
    # Production GW stress model
    "GroundwaterStressModelLoader",
    "get_gw_stress_loader",
    "GroundwaterPredictionService",
    "get_gw_prediction_service",
    "HistoricalTelemetryService",
    "get_historical_telemetry_service",
    "TelemetryResult",
    "TelemetryFeatures",
    "HistoryQualityReport",
    "FallbackMetadata",
    "HistorySummary",
    "ModelLoadError",
    "ArtifactValidationError",
    "FeatureSchemaMismatchError",
    "FeatureReconstructionError",
    "FeatureValidationError",
    "ModelNotReadyError",
    "HistoricalContextUnavailableError",
    "PredictionError",
]

