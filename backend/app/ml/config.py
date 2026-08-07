"""
Configuration settings for the ML module.

Contains constants and configuration paths used across the ML package.
"""

import os
from pathlib import Path

# Base directories
BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
DATA_DIR: Path = BASE_DIR / "data"

# Directory where trained models will be saved or loaded from
MODEL_DIR: str = os.getenv("ML_MODEL_DIR", "models/")

# Random state for reproducibility in training and data splitting
RANDOM_STATE: int = 42

# Default test size proportion for train/test splits
TEST_SIZE: float = 0.2

# Default filename for the primary trained model
MODEL_FILENAME: str = "crop_prediction_model.pkl"

# Dataset paths
CROP_DATA_RAW: Path = DATA_DIR / "crops" / "Crop_recommendation.csv"
CROP_DATA_PROCESSED: Path = DATA_DIR / "processed" / "crops" / "crop_clean.csv"

GW_DATA_2021_2025: Path = DATA_DIR / "groundwater" / "gwl_tel_6_hourly_rajasthan_gw_rj_2021_2025.csv"
GW_DATA_1991_2020: Path = DATA_DIR / "groundwater" / "Rajasthan-GW_Data_From_1991_to_2020.csv"
GROUNDWATER_DATA_RAW: Path = GW_DATA_2021_2025 if GW_DATA_2021_2025.exists() else GW_DATA_1991_2020
GROUNDWATER_DATA_PROCESSED: Path = DATA_DIR / "processed" / "groundwater" / "groundwater_clean.csv"

SOIL_DATA_RAW: Path = DATA_DIR / "soil" / "Nutrient-count.csv"
SOIL_DATA_PROCESSED: Path = DATA_DIR / "processed" / "soil" / "soil_clean.csv"

DISTRICT_DATA_RAW: Path = DATA_DIR / "districts" / "RAJASTHAN_DISTRICTS.geojson"
DISTRICT_DATA_PROCESSED: Path = DATA_DIR / "processed" / "districts" / "districts_clean.geojson"

WEATHER_DATA_RAW: Path = DATA_DIR / "weather" / "weather_raw.csv"
WEATHER_DATA_PROCESSED: Path = DATA_DIR / "processed" / "weather" / "weather_clean.csv"

# ---------------------------------------------------------------------------
# Production Groundwater Stress Model — AquaMind_GW_Model_v1.0
# ---------------------------------------------------------------------------
# All paths are relative to this package and resolved via pathlib so they
# remain portable across operating systems.  Every value can be overridden
# through an environment variable for deployment flexibility.
# ---------------------------------------------------------------------------

# Root directory for production groundwater model artifacts
GW_MODEL_DIR: Path = Path(os.getenv(
    "GW_MODEL_DIR",
    str(Path(__file__).resolve().parent / "models"),
))

# Current approved model version identifier
GW_MODEL_VERSION: str = os.getenv("GW_MODEL_VERSION", "v1.0")

# Individual artifact filenames (override only if artefact naming changes)
GW_MODEL_FILENAME: str = os.getenv(
    "GW_MODEL_FILENAME", "groundwater_stress_model.pkl"
)
GW_FEATURE_LIST_FILENAME: str = os.getenv(
    "GW_FEATURE_LIST_FILENAME", "feature_list.json"
)
GW_METADATA_FILENAME: str = os.getenv(
    "GW_METADATA_FILENAME", "model_metadata.json"
)
GW_METRICS_FILENAME: str = os.getenv(
    "GW_METRICS_FILENAME", "training_metrics.json"
)
GW_LABEL_ENCODER_FILENAME: str = os.getenv(
    "GW_LABEL_ENCODER_FILENAME", "label_encoder.pkl"
)

# Fully-resolved artifact paths (derived — no need to override directly)
GW_MODEL_PATH: Path = Path(GW_MODEL_DIR) / GW_MODEL_FILENAME
GW_FEATURE_LIST_PATH: Path = Path(GW_MODEL_DIR) / GW_FEATURE_LIST_FILENAME
GW_METADATA_PATH: Path = Path(GW_MODEL_DIR) / GW_METADATA_FILENAME
GW_METRICS_PATH: Path = Path(GW_MODEL_DIR) / GW_METRICS_FILENAME
GW_LABEL_ENCODER_PATH: Path = Path(GW_MODEL_DIR) / GW_LABEL_ENCODER_FILENAME
