"""
Model evaluation module.

Contains utilities and classes for assessing the performance of trained models
using various metrics.
"""

import math
from typing import Any, Dict
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)


class ModelEvaluatorError(Exception):
    """Custom exception raised for errors during model evaluation."""
    pass


class ModelEvaluator:
    """
    Class responsible for evaluating machine learning models.
    """

    def __init__(self, model: Any) -> None:
        """
        Initialize the ModelEvaluator.

        Args:
            model: The trained machine learning model to evaluate.
        """
        self.model = model

    def evaluate(self, X_test: pd.DataFrame, y_test: pd.Series) -> Dict[str, float]:
        """
        Evaluate the model on a test dataset.

        Args:
            X_test: The feature dataset for testing.
            y_test: The true target values for testing.

        Returns:
            A dictionary of evaluation metrics (e.g., accuracy, precision, recall).
            
        Raises:
            ModelEvaluatorError: If prediction or metric computation fails.
        """
        if self.model is None:
            raise ModelEvaluatorError("Model has not been initialized.")

        try:
            predictions = self.model.predict(X_test)
        except Exception as e:
            raise ModelEvaluatorError(f"Model prediction failed: {str(e)}") from e

        try:
            # Determine if model is classifier or regressor
            is_classifier = hasattr(self.model, "predict_proba") or hasattr(self.model, "classes_")

            if is_classifier:
                metrics = {
                    'accuracy': float(accuracy_score(y_test, predictions)),
                    'precision': float(precision_score(y_test, predictions, average='weighted', zero_division=0)),
                    'recall': float(recall_score(y_test, predictions, average='weighted', zero_division=0)),
                    'f1_score': float(f1_score(y_test, predictions, average='weighted', zero_division=0))
                }
            else:
                mse = mean_squared_error(y_test, predictions)
                metrics = {
                    'mae': float(mean_absolute_error(y_test, predictions)),
                    'mse': float(mse),
                    'rmse': float(math.sqrt(mse)),
                    'r2_score': float(r2_score(y_test, predictions))
                }
            return metrics
        except Exception as e:
            raise ModelEvaluatorError(f"Metric computation failed: {str(e)}") from e
