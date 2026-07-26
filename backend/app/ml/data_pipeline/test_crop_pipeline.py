"""
Executable test script to run and verify the CropPreprocessor pipeline.
"""

import logging
import sys
from pathlib import Path

# Ensure backend directory is in the import path
backend_path = Path(__file__).resolve().parent.parent.parent.parent
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from app.ml.config import CROP_DATA_RAW, CROP_DATA_PROCESSED
from app.ml.data_pipeline.crop_preprocessor import CropPreprocessor

# Configure logging to display stdout clearly
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

logger = logging.getLogger("TestCropPipeline")


def test_pipeline():
    logger.info("=== Starting Crop Preprocessor Pipeline Verification ===")
    logger.info(f"Raw Data Path Configured: {CROP_DATA_RAW}")
    logger.info(f"Cleaned Data Path Configured: {CROP_DATA_PROCESSED}")

    # Verify raw file exists before running
    if not CROP_DATA_RAW.exists():
        logger.error(f"Raw dataset file does not exist at expected location: {CROP_DATA_RAW}")
        sys.exit(1)

    try:
        # Instantiate the CropPreprocessor
        preprocessor = CropPreprocessor(
            dataset_path=CROP_DATA_RAW,
            output_path=CROP_DATA_PROCESSED
        )

        # Run pipeline
        report = preprocessor.run_pipeline()

        # Print report
        print("\n" + "=" * 50)
        print("CROP PREPROCESSING SUMMARY REPORT:")
        print("=" * 50)
        for key, val in report.items():
            print(f"{key:<25}: {val}")
        print("=" * 50 + "\n")

        # Verify assertions
        assert report["Status"] == "SUCCESS", "Pipeline execution status was not SUCCESS"
        assert CROP_DATA_PROCESSED.exists(), f"Cleaned dataset output file was not created: {CROP_DATA_PROCESSED}"
        
        # Verify the content of output file
        import pandas as pd
        df_clean = pd.read_csv(CROP_DATA_PROCESSED)
        
        # Verify required columns are present and standardized
        expected_cols = ["n", "p", "k", "temperature", "humidity", "ph", "rainfall", "label"]
        for col in expected_cols:
            assert col in df_clean.columns, f"Cleaned dataset is missing column: {col}"
        
        # Verify duplicates are dropped
        assert not df_clean.duplicated().any(), "Cleaned dataset contains duplicate rows"
        
        # Verify NaNs are resolved
        assert df_clean.isna().sum().sum() == 0, "Cleaned dataset contains missing values"

        logger.info("✓ Crop Preprocessor Pipeline verification passed successfully!")

    except Exception as e:
        logger.exception(f"Pipeline verification failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    test_pipeline()
