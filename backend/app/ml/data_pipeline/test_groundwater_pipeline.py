"""
Executable test script to run and verify the GroundwaterPreprocessor pipeline.
"""

import logging
import sys
from pathlib import Path

# Ensure backend directory is in the import path
backend_path = Path(__file__).resolve().parent.parent.parent.parent
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from app.ml.config import GROUNDWATER_DATA_RAW, GROUNDWATER_DATA_PROCESSED
from app.ml.data_pipeline.groundwater_preprocessor import GroundwaterPreprocessor

# Configure logging to display stdout clearly
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

logger = logging.getLogger("TestGroundwaterPipeline")


def test_pipeline():
    logger.info("=== Starting Groundwater Preprocessor Pipeline Verification ===")
    logger.info(f"Raw Data Path Configured: {GROUNDWATER_DATA_RAW}")
    logger.info(f"Cleaned Data Path Configured: {GROUNDWATER_DATA_PROCESSED}")

    # Verify raw file exists before running
    if not GROUNDWATER_DATA_RAW.exists():
        logger.error(f"Raw dataset file does not exist at expected location: {GROUNDWATER_DATA_RAW}")
        sys.exit(1)

    try:
        # Instantiate the GroundwaterPreprocessor
        preprocessor = GroundwaterPreprocessor(
            dataset_path=GROUNDWATER_DATA_RAW,
            output_path=GROUNDWATER_DATA_PROCESSED
        )

        # Run pipeline
        report = preprocessor.run_pipeline()

        # Print report
        print("\n" + "=" * 50)
        print("GROUNDWATER PREPROCESSING SUMMARY REPORT:")
        print("=" * 50)
        for key, val in report.items():
            print(f"{key:<25}: {val}")
        print("=" * 50 + "\n")

        # Verify assertions
        assert report["Status"] == "SUCCESS", "Pipeline execution status was not SUCCESS"
        assert GROUNDWATER_DATA_PROCESSED.exists(), f"Cleaned dataset output file was not created: {GROUNDWATER_DATA_PROCESSED}"
        
        # Verify the content of output file
        import pandas as pd
        df_clean = pd.read_csv(GROUNDWATER_DATA_PROCESSED)
        
        # Verify required columns are present and standardized
        assert "district" in df_clean.columns, "Cleaned dataset is missing 'district' column"
        assert "year" in df_clean.columns, "Cleaned dataset is missing 'year' column"
        assert "groundwater_level_telemetry_quadridaily_(meter)" in df_clean.columns, "Cleaned dataset is missing measurement column"
        
        # Verify duplicates are dropped
        assert not df_clean.duplicated().any(), "Cleaned dataset contains duplicate rows"
        
        # Verify NaNs are resolved
        assert df_clean.isna().sum().sum() == 0, "Cleaned dataset contains missing values"

        # Verify year type is integer
        assert df_clean["year"].dtype in ("int64", "int32"), f"Year column is not integer: {df_clean['year'].dtype}"

        # Verify district names title-case formatting
        districts = df_clean["district"].unique()
        for d in districts:
            assert d == d.title(), f"District '{d}' is not in title case"

        logger.info("✓ Groundwater Preprocessor Pipeline verification passed successfully!")

    except Exception as e:
        logger.exception(f"Pipeline verification failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    test_pipeline()
