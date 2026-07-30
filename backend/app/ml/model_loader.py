"""
Model loading module.

Responsible for retrieving and loading saved machine learning models
from disk or external storage.
"""

import os
import sys
from pathlib import Path
import logging
from typing import Any, Dict, Optional, Union
import joblib

# Add backend directory to sys.path to enable direct script execution
backend_path = Path(__file__).resolve().parent.parent.parent
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from app.ml.config import MODEL_DIR

# Set up logging configuration for console output when running directly
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("ModelLoader")


class ModelLoaderError(Exception):
    """Base exception class for model loader errors."""
    pass


class InvalidModelArtifactError(ModelLoaderError):
    """Raised when the loaded model artifact is invalid or corrupt."""
    pass


class ModelLoader:
    """
    Class responsible for loading machine learning models.
    """

    @staticmethod
    def load_model(file_path: Union[str, Path]) -> Dict[str, Any]:
        """
        Load a machine learning model artifact from a file.

        Args:
            file_path: The path to the saved model file.

        Returns:
            The loaded model artifact dictionary containing model, preprocessor, and metadata.

        Raises:
            FileNotFoundError: If the model file does not exist.
            InvalidModelArtifactError: If the artifact is not a dictionary or lacks required keys.
            ModelLoaderError: For other loading errors.
        """
        path = Path(file_path)
        logger.info(f"Attempting to load model from: {path}")

        if not path.exists():
            error_msg = f"Model file not found at path: {path.absolute()}"
            logger.error(error_msg)
            raise FileNotFoundError(error_msg)

        try:
            artifact = joblib.load(path)
        except Exception as e:
            error_msg = f"Failed to load model file with joblib: {e}"
            logger.exception(error_msg)
            raise ModelLoaderError(error_msg) from e

        if not isinstance(artifact, dict):
            error_msg = f"Model artifact at {path} is not a dictionary."
            logger.error(error_msg)
            raise InvalidModelArtifactError(error_msg)

        if "model" not in artifact or "preprocessor" not in artifact:
            error_msg = f"Model artifact at {path} is missing required keys ('model', 'preprocessor')."
            logger.error(error_msg)
            raise InvalidModelArtifactError(error_msg)

        # Fix scikit-learn version unpickling compatibility for SimpleImputer (_fill_dtype vs _fit_dtype)
        prep_obj = artifact.get("preprocessor")
        if prep_obj and hasattr(prep_obj, "preprocessor") and hasattr(prep_obj.preprocessor, "transformers_"):
            for name, trans, cols in prep_obj.preprocessor.transformers_:
                if hasattr(trans, "named_steps"):
                    imp = trans.named_steps.get("imputer")
                    if imp and not hasattr(imp, "_fill_dtype"):
                        imp._fill_dtype = getattr(imp, "_fit_dtype", float)

        logger.info(f"Successfully loaded model artifact from {path}")
        return artifact

    @staticmethod
    def get_latest_model(directory: Union[str, Path]) -> Optional[Dict[str, Any]]:
        """
        Load the most recently saved model artifact from a directory.

        Args:
            directory: The directory containing saved models.

        Returns:
            The loaded model artifact dictionary, or None if no models are found.

        Raises:
            ModelLoaderError: For loading errors.
        """
        dir_path = Path(directory)
        logger.info(f"Searching for the latest model in: {dir_path}")

        if not dir_path.exists() or not dir_path.is_dir():
            logger.warning(f"Directory {dir_path} does not exist or is not a directory.")
            return None

        pkl_files = list(dir_path.glob("*.pkl"))
        if not pkl_files:
            logger.info(f"No *.pkl files found in {dir_path}")
            return None

        # Sort by modification time descending
        latest_file = max(pkl_files, key=lambda p: p.stat().st_mtime)
        logger.info(f"Latest model file identified: {latest_file}")
        return ModelLoader.load_model(latest_file)

    @staticmethod
    def load_crop_model() -> Dict[str, Any]:
        """
        Convenience method to load the crop prediction model.

        Returns:
            The loaded crop model artifact.
        """
        model_path = Path(MODEL_DIR) / "crop_prediction_model.pkl"
        return ModelLoader.load_model(model_path)

    @staticmethod
    def load_groundwater_model() -> Dict[str, Any]:
        """
        Convenience method to load the groundwater prediction model.

        Returns:
            The loaded groundwater model artifact.
        """
        model_path = Path(MODEL_DIR) / "groundwater_prediction_model.pkl"
        return ModelLoader.load_model(model_path)

    @staticmethod
    def load_groundwater_gb_model() -> Dict[str, Any]:
        """
        Load the Phase 5 Groundwater GradientBoostingRegressor model (v1).
        """
        import json
        possible_paths = [
            Path(MODEL_DIR) / "groundwater_gb_model_v1.pkl",
            Path(__file__).resolve().parent.parent.parent / "models" / "groundwater_gb_model_v1.pkl",
            Path(__file__).resolve().parent.parent.parent.parent / "models" / "groundwater_gb_model_v1.pkl",
        ]
        model_path = None
        for p in possible_paths:
            if p.exists():
                model_path = p
                break

        if not model_path:
            raise FileNotFoundError(f"Groundwater GB v1 model not found in any of: {possible_paths}")

        raw_pipeline = joblib.load(model_path)

        base_dir = model_path.parent
        feature_list_path = base_dir / "feature_list.json"
        feature_meta_path = base_dir / "feature_metadata.json"
        model_info_path = base_dir / "model_info.json"

        feature_list = []
        if feature_list_path.exists():
            with open(feature_list_path, "r") as f:
                feature_list = json.load(f)

        feature_metadata = {}
        if feature_meta_path.exists():
            with open(feature_meta_path, "r") as f:
                feature_metadata = json.load(f)

        model_info = {}
        if model_info_path.exists():
            with open(model_info_path, "r") as f:
                model_info = json.load(f)

        return {
            "model": raw_pipeline,
            "feature_list": feature_list,
            "feature_metadata": feature_metadata,
            "model_info": model_info
        }


if __name__ == "__main__":
    # Temporarily disable standard logging logs so the main print match expected formatting
    logging.getLogger().setLevel(logging.WARNING)

    print("===== AquaMind Model Loader =====\n")
    print("Found Models:")
    crop_path = Path(MODEL_DIR) / "crop_prediction_model.pkl"
    gw_path = Path(MODEL_DIR) / "groundwater_prediction_model.pkl"
    
    if crop_path.exists():
        print("✓ crop_prediction_model.pkl")
    else:
        print("✗ crop_prediction_model.pkl")
        
    if gw_path.exists():
        print("✓ groundwater_prediction_model.pkl")
    else:
        print("✗ groundwater_prediction_model.pkl")

    print("\nLoading crop model...")
    try:
        crop_model = ModelLoader.load_crop_model()
        print("Success")
        print(f"  model type        : {type(crop_model['model']).__name__}")
        print(f"  task type         : {crop_model.get('task_type', 'N/A')}")
        print(f"  target column     : {crop_model.get('target_name', 'N/A')}")
        print(f"  number of features: {len(crop_model.get('feature_names', []))}")
        print("  evaluation metrics:")
        for metric, val in crop_model.get('metrics', {}).items():
            if metric != 'confusion_matrix':
                print(f"    {metric}: {val}")
    except Exception as e:
        print(f"Failed to load crop model: {e}")

    print("\nLoading groundwater model...")
    try:
        gw_model = ModelLoader.load_groundwater_model()
        print("Success")
        print(f"  model type        : {type(gw_model['model']).__name__}")
        print(f"  task type         : {gw_model.get('task_type', 'N/A')}")
        print(f"  target column     : {gw_model.get('target_name', 'N/A')}")
        print(f"  number of features: {len(gw_model.get('feature_names', []))}")
        print("  evaluation metrics:")
        for metric, val in gw_model.get('metrics', {}).items():
            if metric != 'confusion_matrix':
                print(f"    {metric}: {val}")
    except Exception as e:
        print(f"Failed to load groundwater model: {e}")
