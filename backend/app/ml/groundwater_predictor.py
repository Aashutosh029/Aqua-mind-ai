"""
Groundwater Predictor Execution Engine.

Wraps the scikit-learn model and preprocessor to execute thread-safe predictions.
"""

import logging
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd

from app.ml.model_loader import ModelLoader
from app.ml.groundwater_feature_engineer import GroundwaterFeatureEngineer, FeatureEngineeringError

logger = logging.getLogger("GroundwaterPredictor")


class PredictorInitializationError(Exception):
    """Raised when GroundwaterPredictor fails to initialize."""
    pass


class InvalidInputDataError(Exception):
    """Raised when input features fail schema or validation checks."""
    pass


class GroundwaterPredictor:
    """
    Inference Manager for Groundwater Level Prediction Model.
    """

    def __init__(self):
        self.model = None
        self.preprocessor = None
        self.feature_list: List[str] = []
        self._is_initialized = False

    def initialize(self) -> None:
        """
        Load model artifact, feature list, and metadata into predictor instance.
        """
        if self._is_initialized:
            return

        try:
            logger.info("Initializing GroundwaterPredictor instance...")
            artifact = ModelLoader.load_groundwater_model()

            self.model = artifact.get("model")
            self.preprocessor = artifact.get("preprocessor")
            self.feature_list = artifact.get("feature_names", artifact.get("feature_list", []))

            self._is_initialized = True
            logger.info("GroundwaterPredictor initialized successfully.")
        except Exception as e:
            logger.exception(f"Failed to initialize GroundwaterPredictor: {e}")
            raise PredictorInitializationError(f"Predictor initialization failed: {e}") from e

    def predict_single(
        self,
        sample: Dict[str, Any],
        historical_levels: Optional[List[float]] = None
    ) -> float:
        """
        Execute prediction for a single user sample.
        """
        if not self._is_initialized:
            self.initialize()

        try:
            raw_district = str(sample.get("district", "Nagaur")).strip().title()
            dt = GroundwaterFeatureEngineer.parse_acquisition_datetime(sample.get("data_acquisition_time"))
            
            raw_sample = {
                "district": raw_district,
                "district_lgd_code": int(sample.get("district_lgd_code") or 107),
                "station": str(sample.get("station") or "RJGW_0025").strip(),
                "tehsil": str(sample.get("tehsil") or raw_district.upper()).strip().upper(),
                "block": str(sample.get("block") or raw_district.upper()).strip().upper(),
                "village": str(sample.get("village") or raw_district).strip().title(),
                "latitude": float(sample.get("latitude") if sample.get("latitude") is not None else 27.20),
                "longitude": float(sample.get("longitude") if sample.get("longitude") is not None else 73.74),
                "year": float(dt.year),
                "month": float(dt.month),
            }

            df = pd.DataFrame([raw_sample])

            if self.preprocessor is not None:
                df_trans = self.preprocessor.transform(df)
                raw_pred = self.model.predict(df_trans)
            else:
                raw_pred = self.model.predict(df)

            prediction = float(raw_pred[0])
            return round(prediction, 4)

        except Exception as e:
            logger.exception(f"Model inference failed: {e}")
            raise RuntimeError(f"Model inference failed: {e}") from e
