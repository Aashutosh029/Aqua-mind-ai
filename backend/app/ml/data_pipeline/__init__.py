"""
AquaMind AI ML Data Preprocessing Pipeline package.

Provides a reusable, standardized preprocessing pipeline including validation,
reporting, and dataset-specific preprocessor skeletons.
"""

from app.ml.data_pipeline.base_preprocessor import BasePreprocessor
from app.ml.data_pipeline.crop_preprocessor import CropPreprocessor
from app.ml.data_pipeline.district_preprocessor import DistrictPreprocessor
from app.ml.data_pipeline.exceptions import (
    DataLoadError,
    DataPipelineError,
    DataSaveError,
    ValidationError,
)
from app.ml.data_pipeline.groundwater_preprocessor import GroundwaterPreprocessor
from app.ml.data_pipeline.report import PreprocessingReport, generate_report
from app.ml.data_pipeline.soil_preprocessor import SoilPreprocessor
from app.ml.data_pipeline.validator import DataValidator, ValidationResult
from app.ml.data_pipeline.weather_preprocessor import WeatherPreprocessor

__all__ = [
    "BasePreprocessor",
    "CropPreprocessor",
    "DistrictPreprocessor",
    "GroundwaterPreprocessor",
    "SoilPreprocessor",
    "WeatherPreprocessor",
    "DataValidator",
    "ValidationResult",
    "PreprocessingReport",
    "generate_report",
    "DataPipelineError",
    "DataLoadError",
    "ValidationError",
    "DataSaveError",
]
