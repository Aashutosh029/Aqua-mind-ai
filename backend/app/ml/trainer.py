"""
Model training module.

Responsible for orchestrating the training of machine learning models
using preprocessed data.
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

import joblib
import pandas as pd
from pandas.api.types import is_numeric_dtype
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
)

# Import the preprocessor class
from app.ml.preprocessing import (
    DataPreprocessor,
    InvalidDataError,
    PreprocessingError,
    TargetColumnNotFoundError,
)


class ModelTrainerError(Exception):
    """Base exception for model training errors."""
    pass


class ModelNotTrainedError(ModelTrainerError):
    """Raised when an operation is requested on an untrained model."""
    pass


class ModelTrainer:
    """
    Class responsible for training and evaluating machine learning models.

    Attributes:
        model (Any): The fitted machine learning model.
        preprocessor (DataPreprocessor): The preprocessor instance for the data pipeline.
        metrics (Dict[str, Any]): Evaluation metrics computed on the test set.
        feature_names (List[str]): List of feature names used for training.
        target_name (str): Name of the target column.
        model_params (Dict[str, Any]): Hyperparameters for the model.
        task_type (str): Either 'classification' or 'regression'.
    """

    def __init__(
        self, 
        model_params: Optional[Dict[str, Any]] = None,
        model: Optional[Any] = None,
        task_type: Optional[str] = None
    ) -> None:
        """
        Initialize the ModelTrainer.

        Args:
            model_params (Optional[Dict[str, Any]]): Hyperparameters for the model.
            model (Optional[Any]): A pre-instantiated custom estimator.
            task_type (Optional[str]): Explicit task type ('classification' or 'regression').
        """
        self.model_params = model_params or {}
        self.model = model or self.model_params.get('estimator')
        self.preprocessor = DataPreprocessor()
        self.metrics: Dict[str, Any] = {}
        self.feature_names: List[str] = []
        self.target_name: str = ""
        self.task_type = task_type or self.model_params.get('task_type', '')
        
        # Internal placeholders for evaluation
        self._X_test: Optional[pd.DataFrame] = None
        self._y_test: Optional[Union[pd.Series, np.ndarray]] = None

    def _determine_task_type(self, y: pd.Series) -> str:
        """
        Determine if the task is classification or regression based on the target variable.

        Args:
            y (pd.Series): The target variable.

        Returns:
            str: 'classification' or 'regression'
        """
        if is_numeric_dtype(y):
            # If numeric but very few unique values, could be classification. 
            if y.dtype == 'bool' or (y.dtype.kind in 'iu' and y.nunique() < 20):
                return 'classification'
            return 'regression'
        return 'classification'

    def _initialize_model(self) -> None:
        """
        Initialize the appropriate scikit-learn model based on the task type.
        """
        # If model is already provided (e.g., custom model passed in constructor/params), do not override it
        if self.model is not None:
            return

        # Pop non-estimator parameters if they exist in model_params
        params = {k: v for k, v in self.model_params.items() if k not in ('estimator', 'task_type')}

        if self.task_type == 'classification':
            self.model = RandomForestClassifier(**params)
        elif self.task_type == 'regression':
            self.model = RandomForestRegressor(**params)
        else:
            raise ModelTrainerError(f"Unknown task type: {self.task_type}")

    def train_from_dataframe(
        self, 
        df: pd.DataFrame, 
        target_column: str,
        task_type: Optional[str] = None
    ) -> None:
        """
        Train the model using a provided pandas DataFrame.

        Args:
            df (pd.DataFrame): The dataset containing features and target.
            target_column (str): The name of the target column to predict.
            task_type (Optional[str]): Explicit task type ('classification' or 'regression').

        Raises:
            ModelTrainerError: If training fails.
            InvalidDataError: If data validation fails.
            TargetColumnNotFoundError: If the target is missing.
        """
        try:
            # Ensure compatibility with the fixes made in preprocessing.py:
            # Since validate_dataframe no longer drops duplicates in place, we deduplicate 
            # here in a copy of df before splitting and validating. This keeps caller-owned 
            # variables clean and avoids shape mismatches while keeping training identical.
            df_clean = df.copy()
            duplicates = df_clean.duplicated().sum()
            if duplicates > 0:
                df_clean.drop_duplicates(inplace=True)
                df_clean.reset_index(drop=True, inplace=True)

            # Data validation
            self.preprocessor.validate_dataframe(df_clean)
            
            # Record target name
            self.target_name = target_column
            
            # Separate features and target
            X, y = self.preprocessor.separate_features_target(df_clean, target_column)
            
            # Determine task type
            # Explicit argument > constructor setting > model_params > auto-detection fallback
            if task_type:
                self.task_type = task_type
            elif not self.task_type:
                self.task_type = self._determine_task_type(y)
                
            self._initialize_model()
            
            # Detect feature types
            self.preprocessor.detect_numeric_columns(X)
            self.preprocessor.detect_categorical_columns(X)
            
            # Build preprocessor pipeline
            self.preprocessor.build_preprocessor()
            
            # Split dataset
            X_train, X_test, y_train, y_test = self.preprocessor.split_dataset(X, y)
            
            # Fit & transform training data
            X_train_processed = self.preprocessor.fit_transform(X_train)
            
            # Save feature names for future reference
            self.feature_names = X_train_processed.columns.tolist()
            
            # Transform test data (save for evaluate)
            self._X_test = self.preprocessor.transform(X_test)
            self._y_test = y_test
            
            # Train the model
            self.model.fit(X_train_processed, y_train)
            
            # Automatically evaluate after training
            self.evaluate()
            
        except (InvalidDataError, TargetColumnNotFoundError) as e:
            raise e
        except Exception as e:
            raise ModelTrainerError(f"Training failed: {str(e)}")

    def train(
        self, 
        file_path: str, 
        target_column: str,
        task_type: Optional[str] = None
    ) -> None:
        """
        Load dataset from file and train the model.

        Args:
            file_path (str): The path to the CSV dataset.
            target_column (str): The name of the target column to predict.
            task_type (Optional[str]): Explicit task type ('classification' or 'regression').

        Raises:
            ModelTrainerError: If loading or training fails.
        """
        try:
            df = self.preprocessor.load_data(file_path)
            self.train_from_dataframe(df, target_column, task_type)
        except PreprocessingError as e:
            raise ModelTrainerError(f"Data preprocessing error: {str(e)}")
        except Exception as e:
            raise ModelTrainerError(f"Failed to train from file: {str(e)}")

    def evaluate(self) -> Dict[str, Any]:
        """
        Evaluate the trained model on the test dataset.

        Returns:
            Dict[str, Any]: A dictionary containing evaluation metrics.

        Raises:
            ModelNotTrainedError: If the model has not been trained yet.
            ModelTrainerError: If test data is not available or evaluation fails.
        """
        if self.model is None:
            raise ModelNotTrainedError("Model must be trained before evaluation.")
        
        if self._X_test is None or self._y_test is None:
            raise ModelTrainerError("Test data is not available. Please train the model first.")

        try:
            predictions = self.model.predict(self._X_test)
            
            if self.task_type == 'classification':
                self.metrics = {
                    'accuracy': float(accuracy_score(self._y_test, predictions)),
                    'precision': float(precision_score(self._y_test, predictions, average='weighted', zero_division=0)),
                    'recall': float(recall_score(self._y_test, predictions, average='weighted', zero_division=0)),
                    'f1_score': float(f1_score(self._y_test, predictions, average='weighted', zero_division=0)),
                    'confusion_matrix': confusion_matrix(self._y_test, predictions).tolist()
                }
            elif self.task_type == 'regression':
                self.metrics = {
                    'mae': float(mean_absolute_error(self._y_test, predictions)),
                    'mse': float(mean_squared_error(self._y_test, predictions)),
                    'rmse': float(np.sqrt(mean_squared_error(self._y_test, predictions))),
                    'r2_score': float(r2_score(self._y_test, predictions))
                }
                
            return self.metrics
        except Exception as e:
            raise ModelTrainerError(f"Evaluation failed: {str(e)}")

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Generate predictions using the trained model.

        Args:
            X (pd.DataFrame): The input features dataframe.

        Returns:
            np.ndarray: The model's predictions.

        Raises:
            ModelNotTrainedError: If the model is not trained.
            ModelTrainerError: If prediction fails.
        """
        if self.model is None:
            raise ModelNotTrainedError("Cannot predict: Model has not been trained.")
            
        try:
            X_processed = self.preprocessor.transform(X)
            predictions = self.model.predict(X_processed)
            return predictions
        except Exception as e:
            raise ModelTrainerError(f"Prediction failed: {str(e)}")

    def save_model(self, path: str) -> None:
        """
        Save the trained model and its associated metadata to disk.

        Args:
            path (str): The file path where the model should be saved.

        Raises:
            ModelNotTrainedError: If there is no trained model to save.
            ModelTrainerError: If saving fails.
        """
        if self.model is None:
            raise ModelNotTrainedError("Cannot save: Model has not been trained.")
            
        try:
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
            
            # We save an artifact containing the model, preprocessor, and metadata
            artifact = {
                'model': self.model,
                'preprocessor': self.preprocessor,
                'metrics': self.metrics,
                'feature_names': self.feature_names,
                'target_name': self.target_name,
                'task_type': self.task_type
            }
            joblib.dump(artifact, path)
        except Exception as e:
            raise ModelTrainerError(f"Failed to save model to {path}. Error: {str(e)}")

    def load_model(self, path: str) -> None:
        """
        Load a trained model and its metadata from disk.

        Args:
            path (str): The file path from where to load the model.

        Raises:
            ModelTrainerError: If loading fails or file does not exist.
        """
        if not os.path.exists(path):
            raise ModelTrainerError(f"Model file not found at path: {path}")
            
        try:
            artifact = joblib.load(path)
            self.model = artifact.get('model')
            self.preprocessor = artifact.get('preprocessor')
            self.metrics = artifact.get('metrics', {})
            self.feature_names = artifact.get('feature_names', [])
            self.target_name = artifact.get('target_name', '')
            self.task_type = artifact.get('task_type', '')
        except Exception as e:
            raise ModelTrainerError(f"Failed to load model from {path}. Error: {str(e)}")

    def get_feature_importance(self) -> Dict[str, float]:
        """
        Get the importance of each feature if the underlying model supports it.

        Returns:
            Dict[str, float]: Dictionary mapping feature names to their importance scores.

        Raises:
            ModelNotTrainedError: If the model has not been trained.
        """
        if self.model is None:
            raise ModelNotTrainedError("Cannot compute feature importance: Model has not been trained.")
            
        if hasattr(self.model, "feature_importances_"):
            importances = self.model.feature_importances_
            if len(importances) == len(self.feature_names):
                return dict(zip(self.feature_names, [float(x) for x in importances]))
            
        return {}

    def get_training_summary(self) -> Dict[str, Any]:
        """
        Get a comprehensive summary of the trained model.

        Returns:
            Dict[str, Any]: Dictionary containing training summary information.

        Raises:
            ModelNotTrainedError: If the model has not been trained.
        """
        if self.model is None:
            raise ModelNotTrainedError("Cannot retrieve summary: Model has not been trained.")
            
        return {
            'task_type': self.task_type,
            'target_name': self.target_name,
            'features_count': len(self.feature_names),
            'feature_names': self.feature_names,
            'model_type': type(self.model).__name__,
            'model_params': self.model.get_params() if hasattr(self.model, 'get_params') else {},
            'metrics': self.metrics
        }


if __name__ == "__main__":
    import sys
    
    # 1. Validate arguments
    if len(sys.argv) < 2:
        print("Usage:")
        print("python app/ml/trainer.py crop")
        print("python app/ml/trainer.py groundwater")
        sys.exit(1)
        
    model_type = sys.argv[1].lower()
    
    from app.ml.config import CROP_DATA_PROCESSED, GROUNDWATER_DATA_PROCESSED, MODEL_DIR
    
    # Define model configurations for easy extensibility
    MODEL_CONFIG = {
        "crop": {
            "dataset": CROP_DATA_PROCESSED,
            "target": "label",
            "filename": "crop_prediction_model.pkl"
        },
        "groundwater": {
            "dataset": GROUNDWATER_DATA_PROCESSED,
            "target": "groundwater_level_telemetry_quadridaily_(meter)",
            "filename": "groundwater_prediction_model.pkl"
        }
    }
    
    # 2. Select configuration based on model type
    if model_type not in MODEL_CONFIG:
        print(f"Unknown model type: {sys.argv[1]}")
        sys.exit(1)
        
    config = MODEL_CONFIG[model_type]
    dataset_path = config["dataset"]
    target_column = config["target"]
    model_filename = config["filename"]
        
    print("=== Aquamind AI Model Trainer ===")
    model_save_path = os.path.join(MODEL_DIR, model_filename)
    
    print(f"Model Type: {model_type}")
    print(f"Dataset path: {dataset_path}")
    print(f"Model save path: {model_save_path}")
    
    # 3. Verify dataset exists
    if not dataset_path.exists():
        print(f"Error: Processed dataset does not exist at {dataset_path}")
        print("Please run the preprocessing pipeline first, e.g.:")
        print("python -m app.ml.data_pipeline.run_all_pipelines")
        sys.exit(1)
        
    # 4. Train model
    try:
        trainer = ModelTrainer()
        print("Training model...")
        trainer.train(str(dataset_path), target_column)
        print("Model training completed successfully!")
        
        # 5. Print evaluation metrics
        print("\nEvaluation Metrics:")
        for metric, val in trainer.metrics.items():
            if metric != 'confusion_matrix':
                print(f"  {metric}: {val}")
                
        # 6. Save model and print save location
        print(f"\nSaving model to {model_save_path}...")
        trainer.save_model(model_save_path)
        print(f"Model saved successfully at {model_save_path}!")
    except Exception as e:
        print(f"Error during training/saving: {e}")
        sys.exit(1)


