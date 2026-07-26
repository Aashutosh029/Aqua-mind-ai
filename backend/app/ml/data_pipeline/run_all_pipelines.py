"""
Orchestrator script to execute all ML preprocessing pipelines sequentially.
"""

import logging
import sys
import time
from pathlib import Path
from typing import Dict, List, Any

# Ensure backend directory is in the import path
backend_path = Path(__file__).resolve().parent.parent.parent.parent
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

logger = logging.getLogger("RunAllPipelines")

from app.ml.config import (
    CROP_DATA_RAW, CROP_DATA_PROCESSED,
    GROUNDWATER_DATA_RAW, GROUNDWATER_DATA_PROCESSED,
    SOIL_DATA_RAW, SOIL_DATA_PROCESSED,
    DISTRICT_DATA_RAW, DISTRICT_DATA_PROCESSED,
    WEATHER_DATA_RAW, WEATHER_DATA_PROCESSED
)
from app.ml.data_pipeline import (
    CropPreprocessor,
    GroundwaterPreprocessor,
    SoilPreprocessor,
    DistrictPreprocessor,
    WeatherPreprocessor
)


def get_mock_weather_data() -> Any:
    """Helper to return a valid mock weather DataFrame for testing."""
    import pandas as pd
    return pd.DataFrame({
        "DateTime": [
            "2026-05-01 12:00:00",
            "2026-05-01 13:00:00",
            "2026-05-01 14:00:00",
            "2026-05-01 15:00:00",
            "2026-05-01 16:00:00"
        ],
        "Temperature": [25.0, 24.5, 26.2, 27.1, 23.9],
        "Humidity": [60.0, 65.0, 58.0, 62.0, 70.0],
        "Rainfall": [0.0, 0.0, 1.2, 0.0, 0.5],
        "Wind Speed": [5.2, 4.8, 6.1, 5.0, 4.2]
    })


def run_all_pipelines() -> bool:
    logger.info("==================================================")
    logger.info("STARTING ALL AQUAMIND AI PREPROCESSING PIPELINES")
    logger.info("==================================================")

    reports: List[Dict[str, Any]] = []
    all_success = True

    # Define all pipeline configurations
    pipelines = [
        {
            "name": "Crop Preprocessor",
            "class": CropPreprocessor,
            "raw_path": CROP_DATA_RAW,
            "processed_path": CROP_DATA_PROCESSED,
            "extra_args": {}
        },
        {
            "name": "Groundwater Preprocessor",
            "class": GroundwaterPreprocessor,
            "raw_path": GROUNDWATER_DATA_RAW,
            "processed_path": GROUNDWATER_DATA_PROCESSED,
            "extra_args": {}
        },
        {
            "name": "Soil Preprocessor",
            "class": SoilPreprocessor,
            "raw_path": SOIL_DATA_RAW,
            "processed_path": SOIL_DATA_PROCESSED,
            "extra_args": {}
        },
        {
            "name": "District Preprocessor",
            "class": DistrictPreprocessor,
            "raw_path": DISTRICT_DATA_RAW,
            "processed_path": DISTRICT_DATA_PROCESSED,
            "extra_args": {}
        },
        {
            "name": "Weather Preprocessor",
            "class": WeatherPreprocessor,
            "raw_path": WEATHER_DATA_RAW,
            "processed_path": WEATHER_DATA_PROCESSED,
            # In actual production, weather data comes from API.
            # We mock the dynamic DataFrame input here.
            "extra_args": {"df_input": get_mock_weather_data()}
        }
    ]

    for p in pipelines:
        logger.info(f"\n--- Running: {p['name']} ---")
        start_time = time.perf_counter()
        
        try:
            # Instantiate and run
            preprocessor = p["class"](
                dataset_path=p["raw_path"],
                output_path=p["processed_path"],
                **p["extra_args"]
            )
            
            report = preprocessor.run_pipeline()
            reports.append(report)
            
            if report["Status"] != "SUCCESS":
                all_success = False
                
        except Exception as e:
            logger.exception(f"Critical failure running pipeline '{p['name']}': {e}")
            all_success = False
            execution_time = time.perf_counter() - start_time
            
            # Append a fallback failed report
            reports.append({
                "Dataset Name": p["raw_path"].name if hasattr(p["raw_path"], "name") else p["name"],
                "Rows Before Cleaning": "N/A",
                "Rows After Cleaning": "N/A",
                "Rows Removed": "N/A",
                "Columns": "N/A",
                "Missing Values Removed": "N/A",
                "Duplicate Rows Removed": "N/A",
                "Execution Time": f"{execution_time:.4f}s",
                "Output Path": str(p["processed_path"]),
                "Status": "FAILED"
            })

    # Render summary table
    print("\n" + "=" * 120)
    print(f"{'AQUAMIND AI PREPROCESSING RUN SUMMARY':^120}")
    print("=" * 120)
    
    # Table headers
    headers = ["Dataset", "Rows Before", "Rows After", "Status", "Execution Time", "Output File"]
    header_format = "| {:<35} | {:<12} | {:<12} | {:<8} | {:<15} | {:<24} |"
    
    print(header_format.format(*headers))
    print("-" * 120)
    
    for r in reports:
        # Extract fields safely
        dataset_name = r.get("Dataset Name", "N/A")
        rows_before = str(r.get("Rows Before Cleaning", "N/A"))
        rows_after = str(r.get("Rows After Cleaning", "N/A"))
        status = r.get("Status", "N/A")
        exec_time = r.get("Execution Time", "N/A")
        output_path = r.get("Output Path", r.get("Output File", "N/A"))
        
        # Shorten output path for display
        if output_path != "N/A":
            p_obj = Path(output_path)
            output_display = f"{p_obj.parent.name}/{p_obj.name}"
        else:
            output_display = "N/A"
            
        print(header_format.format(dataset_name, rows_before, rows_after, status, exec_time, output_display))
        
    print("=" * 120 + "\n")

    if all_success:
        logger.info("✓ All pipelines executed successfully!")
        return True
    else:
        logger.error("✗ One or more pipelines encountered errors during execution.")
        return False


if __name__ == "__main__":
    success = run_all_pipelines()
    sys.exit(0 if success else 1)
