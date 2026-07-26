"""
Executable test script to run and verify the WeatherPreprocessor pipeline on mock data.
"""

import logging
import sys
from pathlib import Path
import pandas as pd
import numpy as np

# Ensure backend directory is in the import path
backend_path = Path(__file__).resolve().parent.parent.parent.parent
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from app.ml.config import WEATHER_DATA_RAW, WEATHER_DATA_PROCESSED
from app.ml.data_pipeline.weather_preprocessor import WeatherPreprocessor

# Configure logging to display stdout clearly
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

logger = logging.getLogger("TestWeatherPipeline")


def test_pipeline():
    logger.info("=== Starting Weather Preprocessor Pipeline Verification ===")

    # 1. Build a mock weather DataFrame representing observations
    mock_data = {
        "DateTime": [
            "2026-05-01 12:00:00",
            "2026-05-01 12:00:00",  # Duplicate row (should be removed)
            "2026-05-01 13:00:00",  # Missing humidity (should be imputed with median 60)
            "2026-05-01 14:00:00",  # Impossible humidity 120% (row should be removed)
            "2026-05-01 15:00:00",  # Impossible temperature -80C (row should be removed)
            "2026-05-01 16:00:00",  # Negative rainfall (row should be removed)
            "2026-05-01 17:00:00",  # Valid row
        ],
        "Temperature": [25.0, 25.0, 27.0, 26.0, -80.0, 24.0, 23.0],
        "Humidity": [60.0, 60.0, np.nan, 120.0, 50.0, 45.0, 55.0],
        "Rainfall": [0.0, 0.0, 0.0, 0.0, 0.0, -10.0, 0.0],
        "Wind Speed": [5.0, 5.0, 4.0, 6.0, 5.0, 4.5, 4.0]
    }
    df_raw = pd.DataFrame(mock_data)
    logger.info(f"Mock raw weather observations:\n{df_raw}")

    try:
        # Instantiate preprocessor with raw mock DataFrame passed in-memory
        preprocessor = WeatherPreprocessor(
            dataset_path=WEATHER_DATA_RAW,
            output_path=WEATHER_DATA_PROCESSED,
            df_input=df_raw
        )

        # Run pipeline
        report = preprocessor.run_pipeline()

        # Print report
        print("\n" + "=" * 50)
        print("WEATHER PREPROCESSING SUMMARY REPORT:")
        print("=" * 50)
        for key, val in report.items():
            print(f"{key:<25}: {val}")
        print("=" * 50 + "\n")

        # Verify assertions
        assert report["Status"] == "SUCCESS", "Pipeline execution status was not SUCCESS"
        assert WEATHER_DATA_PROCESSED.exists(), f"Cleaned dataset output file was not created: {WEATHER_DATA_PROCESSED}"
        
        # Verify the content of output file
        df_clean = pd.read_csv(WEATHER_DATA_PROCESSED)
        logger.info(f"Preprocessed weather observations:\n{df_clean}")
        
        # Expected remaining rows:
        # - Row 0 (Valid)
        # - Row 1 (Duplicate -> removed)
        # - Row 2 (Missing humidity -> imputed, valid -> kept)
        # - Row 3 (Impossible humidity 120% -> removed)
        # - Row 4 (Impossible temperature -80C -> removed)
        # - Row 5 (Negative rainfall -> removed)
        # - Row 6 (Valid -> kept)
        # Remaining valid rows: Row 0, Row 2 (imputed), Row 6. Total: 3 rows.
        assert len(df_clean) == 3, f"Expected 3 rows after cleaning, got: {len(df_clean)}"
        
        # Verify required columns are present and standardized
        expected_cols = ["datetime", "temperature", "humidity", "rainfall", "wind_speed"]
        for col in expected_cols:
            assert col in df_clean.columns, f"Cleaned dataset is missing column: {col}"
        
        # Verify duplicates are dropped
        assert not df_clean.duplicated().any(), "Cleaned dataset contains duplicate rows"
        
        # Verify NaNs are resolved
        assert df_clean.isna().sum().sum() == 0, "Cleaned dataset contains missing values"

        # Verify type float for measurement columns
        for col in ["temperature", "humidity", "rainfall", "wind_speed"]:
            assert df_clean[col].dtype == "float64", f"Column '{col}' is not float64"

        # Verify missing humidity was imputed with median (which is (60 + 55) / 2 = 57.5 or median of remaining/original)
        # Median of [60, 50, 45, 55] is 52.5. Let's make sure it's not null.
        assert df_clean.loc[1, "humidity"] == 57.5, f"Imputed value mismatch: {df_clean.loc[1, 'humidity']}"

        logger.info("✓ Weather Preprocessor Pipeline verification passed successfully!")

    except Exception as e:
        logger.exception(f"Pipeline verification failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    test_pipeline()
