"""
Crop Prediction Service Module.

Provides the service layer that coordinates request processing, 
ML model prediction execution, and response conversion.
"""

import threading
from pathlib import Path
from typing import Any, Dict

from app.core.logger import logger
from app.ml.config import BASE_DIR, MODEL_DIR
from app.ml.predictor import CropPredictor, PredictorError
from app.schemas.crop_prediction import CropPredictionRequest, CropPredictionResponse


class CropPredictionServiceError(Exception):
    """Base exception class for CropPredictionService errors."""
    pass


class ModelLoadError(CropPredictionServiceError):
    """Raised when the ML model fails to load successfully."""
    pass


class PredictionFailedError(CropPredictionServiceError):
    """Raised when prediction execution or validation fails."""
    pass


class CropPredictionService:
    """
    Service responsible for managing the CropPredictor and executing inferences.
    This service acts as a stateless layer between the FastAPI route handlers and the ML engine.
    """

    def __init__(self) -> None:
        """
        Initialize the service and setup lazy loading flags.
        """
        self.predictor = CropPredictor()
        self._model_loaded = False
        self._lock = threading.Lock()

    def ensure_model_loaded(self) -> None:
        """
        Load the crop recommendation model from disk into the CropPredictor in a thread-safe manner.
        """
        if not self._model_loaded:
            with self._lock:
                if not self._model_loaded:
                    self._load_model()
                    self._model_loaded = True

    def _load_model(self) -> None:
        """
        Internal method to load the model file.
        
        Raises:
            ModelLoadError: If loading the serialized model file fails.
        """
        try:
            model_path = Path(MODEL_DIR) / "crop_prediction_model.pkl"
            if not model_path.exists():
                model_path = BASE_DIR / MODEL_DIR / "crop_prediction_model.pkl"

            logger.info(f"Loading crop prediction model from: {model_path.resolve()}")
            self.predictor.load(str(model_path))
            logger.info("Crop prediction model loaded successfully.")
        except Exception as e:
            logger.exception(f"Failed to load crop prediction model: {e}")
            raise ModelLoadError(f"Model initialization failed: {str(e)}") from e

    def predict(self, request: CropPredictionRequest) -> CropPredictionResponse:
        """
        Run crop recommendation inference on the input request.

        Args:
            request (CropPredictionRequest): User input soil and weather characteristics.

        Returns:
            CropPredictionResponse: The recommended crop and prediction confidence.

        Raises:
            PredictionFailedError: If input validation or prediction fails.
            CropPredictionServiceError: For unexpected runtime execution failures.
        """
        # Ensure model is initialized
        self.ensure_model_loaded()

        sample: Dict[str, Any] = request.model_dump()
        
        try:
            result = self.predictor.predict_single(sample)
            
            prediction = result.get("prediction")
            confidence = result.get("confidence")

            if prediction is None:
                raise PredictionFailedError("Prediction engine returned an empty result.")

            if confidence is None:
                confidence = 1.0

            return CropPredictionResponse(
                prediction=str(prediction),
                confidence=float(confidence)
            )

        except PredictorError as e:
            logger.error(f"Predictor error encountered: {e}")
            raise PredictionFailedError(str(e)) from e
        except Exception as e:
            logger.exception(f"Unexpected prediction error: {e}")
            raise CropPredictionServiceError(f"Failed to process prediction request: {str(e)}") from e


# Instantiate a singleton service instance. Model will be loaded lazily on demand or during application startup.
crop_prediction_service = CropPredictionService()
