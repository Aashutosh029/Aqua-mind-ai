"""
Executable test script to run and verify the DistrictPreprocessor pipeline.
"""

import logging
import sys
from pathlib import Path

# Ensure backend directory is in the import path
backend_path = Path(__file__).resolve().parent.parent.parent.parent
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from app.ml.config import DISTRICT_DATA_RAW, DISTRICT_DATA_PROCESSED
from app.ml.data_pipeline.district_preprocessor import DistrictPreprocessor

# Configure logging to display stdout clearly
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

logger = logging.getLogger("TestDistrictPipeline")


def test_pipeline():
    logger.info("=== Starting District Preprocessor Pipeline Verification ===")
    logger.info(f"Raw Data Path Configured: {DISTRICT_DATA_RAW}")
    logger.info(f"Cleaned Data Path Configured: {DISTRICT_DATA_PROCESSED}")

    # Verify raw file exists before running
    if not DISTRICT_DATA_RAW.exists():
        logger.error(f"Raw dataset file does not exist at expected location: {DISTRICT_DATA_RAW}")
        sys.exit(1)

    try:
        # Instantiate the DistrictPreprocessor
        preprocessor = DistrictPreprocessor(
            dataset_path=DISTRICT_DATA_RAW,
            output_path=DISTRICT_DATA_PROCESSED
        )

        # Run pipeline
        report = preprocessor.run_pipeline()

        # Print report
        print("\n" + "=" * 50)
        print("DISTRICT PREPROCESSING SUMMARY REPORT:")
        print("=" * 50)
        for key, val in report.items():
            print(f"{key:<25}: {val}")
        print("=" * 50 + "\n")

        # Verify assertions
        assert report["Status"] == "SUCCESS", "Pipeline execution status was not SUCCESS"
        assert DISTRICT_DATA_PROCESSED.exists(), f"Cleaned dataset output file was not created: {DISTRICT_DATA_PROCESSED}"
        
        # Verify the content of output file using geopandas
        import geopandas as gpd
        gdf_clean = gpd.read_file(DISTRICT_DATA_PROCESSED)
        
        # Verify required columns are present and standardized
        assert "dtname" in gdf_clean.columns, "Cleaned dataset is missing 'dtname' column"
        assert "geometry" in gdf_clean.columns, "Cleaned dataset is missing 'geometry' column"
        
        # Verify duplicates are dropped (no duplicate district names)
        assert not gdf_clean["dtname"].duplicated().any(), "Cleaned dataset contains duplicate district names"
        
        # Verify NaNs are resolved for district name
        assert gdf_clean["dtname"].isna().sum() == 0, "Cleaned dataset contains missing names"

        # Verify all geometries are valid
        assert gdf_clean.geometry.is_valid.all(), "Cleaned dataset contains invalid geometries"

        # Verify CRS is EPSG:4326
        assert gdf_clean.crs.to_epsg() == 4326, f"Cleaned CRS is not EPSG:4326, got: {gdf_clean.crs}"

        # Verify district names title-case formatting
        districts = gdf_clean["dtname"].unique()
        for d in districts:
            assert d == d.title(), f"District '{d}' is not in title case"

        logger.info("✓ District Preprocessor Pipeline verification passed successfully!")

    except Exception as e:
        logger.exception(f"Pipeline verification failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    test_pipeline()
