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

GROUNDWATER_DATA_RAW: Path = DATA_DIR / "groundwater" / "Rajasthan-GW_Data_From_1991_to_2020.csv"
GROUNDWATER_DATA_PROCESSED: Path = DATA_DIR / "processed" / "groundwater" / "groundwater_clean.csv"

SOIL_DATA_RAW: Path = DATA_DIR / "soil" / "Nutrient-count.csv"
SOIL_DATA_PROCESSED: Path = DATA_DIR / "processed" / "soil" / "soil_clean.csv"

DISTRICT_DATA_RAW: Path = DATA_DIR / "districts" / "RAJASTHAN_DISTRICTS.geojson"
DISTRICT_DATA_PROCESSED: Path = DATA_DIR / "processed" / "districts" / "districts_clean.geojson"

WEATHER_DATA_RAW: Path = DATA_DIR / "weather" / "weather_raw.csv"
WEATHER_DATA_PROCESSED: Path = DATA_DIR / "processed" / "weather" / "weather_clean.csv"
