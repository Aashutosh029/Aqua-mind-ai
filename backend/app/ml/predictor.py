"""
Prediction module.

Handles making inferences and predictions using trained machine learning models.
"""

import os
import sys
from pathlib import Path

# Add backend directory to sys.path to enable direct script execution
backend_path = Path(__file__).resolve().parent.parent.parent
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from typing import Any, Dict, List, Optional, Union

import numpy as np
import pandas as pd

# Assuming DataPreprocessor handles data transformations
from app.ml.preprocessing import DataPreprocessor
from app.ml.model_loader import ModelLoader


class PredictorError(Exception):
    """Base exception for predictor errors."""
    pass


class ModelNotLoadedError(PredictorError):
    """Raised when predictions are attempted before loading the model."""
    pass


class InvalidInputDataError(PredictorError):
    """Raised when the input data fails validation."""
    pass


class CropPredictor:
    """
    Class responsible for generating predictions using a pre-trained machine learning model.
    It applies the required data preprocessing steps before making inferences.

    Attributes:
        model (Any): The loaded machine learning model.
        preprocessor (DataPreprocessor): The loaded preprocessor pipeline.
        feature_names (List[str]): List of expected feature names for validation.
        target_name (str): The target column name (e.g., crop).
        task_type (str): 'classification' or 'regression'.
    """

    def __init__(self) -> None:
        """Initialize an empty CropPredictor."""
        self.model: Optional[Any] = None
        self.preprocessor: Optional[DataPreprocessor] = None
        self.feature_names: List[str] = []
        self.target_name: str = ""
        self.task_type: str = ""

    def load(self, model_path: str, preprocessor_path: Optional[str] = None) -> None:
        """
        Load the trained model and its associated preprocessor from disk using ModelLoader.

        If preprocessor_path is None, it assumes the preprocessor was saved as part 
        of the model artifact (as done in ModelTrainer).

        Args:
            model_path (str): The file path to the saved model artifact.
            preprocessor_path (Optional[str]): The file path to the saved preprocessor.
                                               Defaults to None.

        Raises:
            PredictorError: If file loading fails.
        """
        try:
            artifact = ModelLoader.load_model(model_path)
            
            self.model = artifact['model']
            loaded_prep = artifact['preprocessor']
            
            if isinstance(loaded_prep, DataPreprocessor):
                self.preprocessor = loaded_prep
            else:
                # Wrap ColumnTransformer in DataPreprocessor
                self.preprocessor = DataPreprocessor()
                self.preprocessor.preprocessor = loaded_prep
                if hasattr(loaded_prep, 'transformers_'):
                    for name, _, cols in loaded_prep.transformers_:
                        if name == 'num':
                            self.preprocessor.numeric_features = list(cols)
                        elif name == 'cat':
                            self.preprocessor.categorical_features = list(cols)
            
            self.feature_names = artifact.get('feature_names', [])
            self.target_name = artifact.get('target_name', '')
            self.task_type = artifact.get('task_type', '')
            
            if preprocessor_path:
                raise PredictorError(
                    "Loading a separate preprocessor file is no longer supported. "
                    "Preprocessor must be part of the model artifact dictionary."
                )
                    
        except Exception as e:
            raise PredictorError(f"Failed to load model and preprocessor: {str(e)}")

    def validate_input(self, data: pd.DataFrame) -> None:
        """
        Validate the incoming data schema against the expected features.

        Args:
            data (pd.DataFrame): The input dataframe to validate.

        Raises:
            InvalidInputDataError: If required features are missing or data is empty.
        """
        if data is None or data.empty:
            raise InvalidInputDataError("Input data cannot be empty or None.")

        if self.preprocessor is not None:
            expected_numeric = getattr(self.preprocessor, 'numeric_features', [])
            expected_categorical = getattr(self.preprocessor, 'categorical_features', [])
            expected_raw_columns = set(expected_numeric + expected_categorical)
            
            if expected_raw_columns:
                missing = expected_raw_columns - set(data.columns)
                if missing:
                    raise InvalidInputDataError(f"Input data is missing required features: {missing}")

    def predict(self, data: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        Perform batch predictions on the provided dataset.

        Args:
            data (pd.DataFrame): The input data for prediction.

        Returns:
            List[Dict[str, Any]]: A list of dictionaries containing structured prediction results.

        Raises:
            ModelNotLoadedError: If the model has not been loaded.
            PredictorError: If prediction fails.
        """
        if self.model is None or self.preprocessor is None:
            raise ModelNotLoadedError("Model or preprocessor has not been loaded.")

        self.validate_input(data)

        try:
            # Preprocess incoming data
            processed_data = self.preprocessor.transform(data)
            
            # Predict
            raw_predictions = self.model.predict(processed_data)
            
            # Attempt to get probabilities if supported
            has_proba = hasattr(self.model, "predict_proba")
            raw_probabilities = self.model.predict_proba(processed_data) if has_proba else None
            
            classes = getattr(self.model, "classes_", None)

            # Convert predictions to native Python types
            native_predictions = [p.item() if hasattr(p, 'item') else p for p in raw_predictions]
            
            # Convert class labels to native Python types
            native_classes = None
            if classes is not None:
                native_classes = [c.item() if hasattr(c, 'item') else c for c in classes]

            results = []
            for i in range(len(raw_predictions)):
                pred_dict: Dict[str, Any] = {
                    "prediction": native_predictions[i]
                }
                
                if raw_probabilities is not None:
                    probas = raw_probabilities[i]
                    pred_dict["probabilities"] = probas.tolist()
                    
                    if native_classes is not None:
                        pred_dict["probabilities_dict"] = dict(zip(native_classes, probas.tolist()))
                        
                    # Calculate confidence as the max probability
                    pred_dict["confidence"] = float(np.max(probas))
                else:
                    pred_dict["confidence"] = None
                    pred_dict["probabilities"] = None
                    
                results.append(pred_dict)

            return results
            
        except Exception as e:
            raise PredictorError(f"Prediction failed: {str(e)}")

    def predict_single(self, sample: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform a prediction on a single data sample.

        Args:
            sample (Dict[str, Any]): A dictionary representing a single data record.

        Returns:
            Dict[str, Any]: A dictionary containing structured prediction results.

        Raises:
            PredictorError: If the prediction fails.
        """
        try:
            df = pd.DataFrame([sample])
            batch_results = self.predict(df)
            return batch_results[0]
        except Exception as e:
            raise PredictorError(f"Failed to process single prediction: {str(e)}")

    def predict_proba(self, data: pd.DataFrame) -> List[List[float]]:
        """
        Generate probability estimates for the given input data.

        Args:
            data (pd.DataFrame): The input features dataframe.

        Returns:
            List[List[float]]: A list of probability scores for each class.

        Raises:
            ModelNotLoadedError: If the model has not been loaded.
            PredictorError: If probability calculation fails or is unsupported.
        """
        if self.model is None or self.preprocessor is None:
            raise ModelNotLoadedError("Model or preprocessor has not been loaded.")
            
        self.validate_input(data)

        if not hasattr(self.model, "predict_proba"):
            raise PredictorError("The loaded model does not support probability estimates.")

        try:
            processed_data = self.preprocessor.transform(data)
            probas = self.model.predict_proba(processed_data)
            return probas.tolist()
        except Exception as e:
            raise PredictorError(f"Failed to generate probabilities: {str(e)}")

    def get_model_metadata(self) -> Dict[str, Any]:
        """
        Retrieve metadata associated with the loaded model.

        Returns:
            Dict[str, Any]: A dictionary containing model metadata.

        Raises:
            ModelNotLoadedError: If the model has not been loaded.
        """
        if self.model is None:
            raise ModelNotLoadedError("Model has not been loaded.")
            
        return {
            "task_type": self.task_type,
            "target_name": self.target_name,
            "expected_raw_features": {
                "numeric": getattr(self.preprocessor, "numeric_features", []),
                "categorical": getattr(self.preprocessor, "categorical_features", [])
            } if self.preprocessor else {},
            "model_type": type(self.model).__name__,
            "classes": getattr(self.model, "classes_", None)
        }


if __name__ == "__main__":
    from app.ml.config import MODEL_DIR, MODEL_FILENAME
    
    print("=== Aquamind AI Crop Predictor ===")
    
    # Define model path
    model_path = os.path.join(MODEL_DIR, MODEL_FILENAME)
    print(f"Model path: {model_path}")
    
    if not os.path.exists(model_path):
        print(f"Error: Model file does not exist at {model_path}")
        print("Please train the model first by running:")
        print("python -m app.ml.trainer")
        sys.exit(1)
        
    try:
        predictor = CropPredictor()
        print("Loading model and preprocessor...")
        predictor.load(model_path)
        print("Model loaded successfully!")
        
        # Print model metadata
        metadata = predictor.get_model_metadata()
        print("\nModel Metadata:")
        print(f"  Model Type: {metadata['model_type']}")
        print(f"  Task Type: {metadata['task_type']}")
        print(f"  Target: {metadata['target_name']}")
        
        # Make a sample prediction (standard crop recommendation sample)
        sample = {
            "n": 90.0,
            "p": 42.0,
            "k": 43.0,
            "temperature": 20.87,
            "humidity": 82.00,
            "ph": 6.50,
            "rainfall": 202.93
        }
        print(f"\nMaking prediction for sample input:\n  {sample}")
        
        result = predictor.predict_single(sample)
        print("\nPrediction Result:")
        print(f"  Predicted Crop: {result['prediction']}")
        if result.get('confidence') is not None:
            print(f"  Confidence: {result['confidence']:.2%}")
            
    except Exception as e:
        print(f"Error during prediction: {e}")
        sys.exit(1)

