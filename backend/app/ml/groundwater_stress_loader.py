"""
Production Model Loader for Groundwater Stress Classification.

Module: backend/app/ml/groundwater_stress_loader.py
Model:  AquaMind_GW_Model_v1.0

Responsibilities
────────────────
• Load all five production artifacts exactly once.
• Validate every artifact (structure, schema, feature alignment).
• Cache deserialized objects for the application lifetime.
• Expose a thread-safe singleton via ``get_loader()``.
• Expose ``get_model_status()`` for internal health checks.

This module does **NOT** perform inference — it only loads and validates.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib

from app.ml.config import (
    GW_FEATURE_LIST_PATH,
    GW_LABEL_ENCODER_PATH,
    GW_METADATA_PATH,
    GW_METRICS_PATH,
    GW_MODEL_DIR,
    GW_MODEL_PATH,
    GW_MODEL_VERSION,
)
from app.ml.exceptions import (
    ArtifactValidationError,
    FeatureSchemaMismatchError,
    ModelLoadError,
    ModelNotReadyError,
)

logger = logging.getLogger("aquamind.ml.gw_stress_loader")

# ---------------------------------------------------------------------------
# Required keys inside each metadata / metrics JSON
# ---------------------------------------------------------------------------
_REQUIRED_METADATA_KEYS = {
    "model_designation",
    "selected_algorithm",
    "feature_count",
}
_REQUIRED_METRICS_SECTIONS = {
    "validation_metrics",
    "heldout_test_metrics",
}


class GroundwaterStressModelLoader:
    """Thread-safe, singleton loader for the production GW stress model.

    Usage
    ─────
    1. Call ``loader.load()`` once during application startup.
    2. Access cached artifacts via properties (``model``, ``feature_list``, …).
    3. Query readiness via ``get_model_status()``.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._loaded = False
        self._validated = False
        self._load_duration_s: Optional[float] = None

        # Cached artifact objects ── populated by ``load()``
        self._model: Any = None
        self._feature_list: List[str] = []
        self._metadata: Dict[str, Any] = {}
        self._metrics: Dict[str, Any] = {}
        self._label_encoder: Any = None
        self._label_encoder_present: bool = False

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def load(self) -> None:
        """Load and validate all production artifacts.

        This method is **idempotent** — repeated calls are no-ops once the
        model has been loaded successfully.

        Raises
        ------
        ModelLoadError
            If the model pickle cannot be deserialized.
        ArtifactValidationError
            If any supporting JSON / pkl artifact fails validation.
        FeatureSchemaMismatchError
            If the model's ``feature_names_in_`` does not match
            ``feature_list.json``.
        """
        if self._loaded:
            logger.debug("Model already loaded — skipping duplicate load request.")
            return

        with self._lock:
            # Double-checked locking
            if self._loaded:
                return

            t0 = time.perf_counter()
            logger.info("Starting production GW stress model load …")
            logger.info("Artifact directory: %s", GW_MODEL_DIR)

            # 1. Model pickle
            self._model = self._load_model()

            # 2. Feature list
            self._feature_list = self._load_feature_list()

            # 3. Metadata
            self._metadata = self._load_metadata()

            # 4. Metrics
            self._metrics = self._load_metrics()

            # 5. Label encoder (optional)
            self._label_encoder, self._label_encoder_present = self._load_label_encoder()

            # 6. Cross-artifact validation — feature alignment
            self._validate_feature_alignment()

            self._load_duration_s = time.perf_counter() - t0
            self._loaded = True
            self._validated = True

            logger.info(
                "Model loaded successfully in %.3f s  |  version=%s  |  features=%d  |  dir=%s",
                self._load_duration_s,
                self.model_version,
                self.feature_count,
                GW_MODEL_DIR,
            )

    # ------------------------------------------------------------------
    # Read-only properties (safe to call from any thread after load)
    # ------------------------------------------------------------------

    @property
    def model(self) -> Any:
        self._assert_ready()
        return self._model

    @property
    def feature_list(self) -> List[str]:
        self._assert_ready()
        return list(self._feature_list)

    @property
    def metadata(self) -> Dict[str, Any]:
        self._assert_ready()
        return dict(self._metadata)

    @property
    def metrics(self) -> Dict[str, Any]:
        self._assert_ready()
        return dict(self._metrics)

    @property
    def label_encoder(self) -> Any:
        self._assert_ready()
        return self._label_encoder

    @property
    def model_name(self) -> str:
        return self._metadata.get("model_designation", "unknown")

    @property
    def model_version(self) -> str:
        return GW_MODEL_VERSION

    @property
    def feature_count(self) -> int:
        return len(self._feature_list)

    @property
    def is_ready(self) -> bool:
        return self._loaded and self._validated

    # ------------------------------------------------------------------
    # Feature validation helper  (for Phase 9.3+ callers)
    # ------------------------------------------------------------------

    def validate_feature_order(self, feature_names: List[str]) -> None:
        """Verify that *feature_names* exactly matches the authoritative schema.

        The authoritative source is ``feature_list.json`` — not the model's
        internal ``feature_names_in_`` attribute, which varies across
        estimator types (sklearn, XGBoost, Pipelines, etc.).

        Parameters
        ----------
        feature_names : list[str]
            The ordered list of feature column names to validate.

        Raises
        ------
        ModelNotReadyError
            If the loader has not been loaded yet.
        FeatureSchemaMismatchError
            If *feature_names* does not match ``feature_list.json`` in
            content or ordering.
        """
        self._assert_ready()

        if feature_names != self._feature_list:
            logger.error(
                "Feature order validation failed — received %d features, "
                "expected %d features from feature_list.json.",
                len(feature_names),
                len(self._feature_list),
            )
            raise FeatureSchemaMismatchError(feature_names, self._feature_list)

        logger.debug("Feature order validated: %d features match.", len(feature_names))

    # ------------------------------------------------------------------
    # Status interface  (Task 3)
    # ------------------------------------------------------------------

    def get_model_status(self) -> Dict[str, Any]:
        """Return a status dictionary suitable for internal health checks.

        Returns a dict even when the model is **not** loaded — callers
        should inspect ``loaded`` and ``ready`` fields.
        """
        return {
            "loaded": self._loaded,
            "ready": self.is_ready,
            "model_name": self._metadata.get("model_designation", "N/A"),
            "model_version": GW_MODEL_VERSION,
            "feature_count": self.feature_count if self._loaded else 0,
            "algorithm": self._metadata.get("selected_algorithm", "N/A"),
            "artifact_directory": str(GW_MODEL_DIR),
            "validation_passed": self._validated,
            "load_duration_s": self._load_duration_s,
            "label_encoder_present": self._label_encoder_present,
        }

    # ------------------------------------------------------------------
    # Private: individual artifact loaders
    # ------------------------------------------------------------------

    @staticmethod
    def _load_model() -> Any:
        """Deserialize the model pickle."""
        path = Path(GW_MODEL_PATH)
        if not path.exists():
            raise ModelLoadError(f"Model file not found: {path}")

        try:
            model = joblib.load(path)
        except Exception as exc:
            raise ModelLoadError(
                f"Failed to deserialize model at {path}: {exc}"
            ) from exc

        logger.info("Model deserialized: %s", type(model).__name__)
        return model

    @staticmethod
    def _load_feature_list() -> List[str]:
        """Load and validate ``feature_list.json``."""
        path = Path(GW_FEATURE_LIST_PATH)
        if not path.exists():
            raise ArtifactValidationError("feature_list.json", f"File not found: {path}")

        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except json.JSONDecodeError as exc:
            raise ArtifactValidationError(
                "feature_list.json", f"Invalid JSON: {exc}"
            ) from exc

        if not isinstance(data, list) or len(data) == 0:
            raise ArtifactValidationError(
                "feature_list.json", "Expected a non-empty JSON list of feature names."
            )

        logger.info("Feature list loaded: %d features.", len(data))
        return data

    @staticmethod
    def _load_metadata() -> Dict[str, Any]:
        """Load and validate ``model_metadata.json``."""
        path = Path(GW_METADATA_PATH)
        if not path.exists():
            raise ArtifactValidationError("model_metadata.json", f"File not found: {path}")

        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except json.JSONDecodeError as exc:
            raise ArtifactValidationError(
                "model_metadata.json", f"Invalid JSON: {exc}"
            ) from exc

        missing = _REQUIRED_METADATA_KEYS - set(data.keys())
        if missing:
            raise ArtifactValidationError(
                "model_metadata.json",
                f"Missing required keys: {sorted(missing)}",
            )

        logger.info(
            "Metadata loaded — model=%s  algorithm=%s  features=%s",
            data.get("model_designation"),
            data.get("selected_algorithm"),
            data.get("feature_count"),
        )
        return data

    @staticmethod
    def _load_metrics() -> Dict[str, Any]:
        """Load and validate ``training_metrics.json``."""
        path = Path(GW_METRICS_PATH)
        if not path.exists():
            raise ArtifactValidationError("training_metrics.json", f"File not found: {path}")

        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except json.JSONDecodeError as exc:
            raise ArtifactValidationError(
                "training_metrics.json", f"Invalid JSON: {exc}"
            ) from exc

        missing = _REQUIRED_METRICS_SECTIONS - set(data.keys())
        if missing:
            raise ArtifactValidationError(
                "training_metrics.json",
                f"Missing required metric sections: {sorted(missing)}",
            )

        val = data.get("validation_metrics", {})
        test = data.get("heldout_test_metrics", {})
        logger.info(
            "Metrics loaded — val_accuracy=%.4f  test_accuracy=%.4f",
            val.get("accuracy", 0.0),
            test.get("accuracy", 0.0),
        )
        return data

    @staticmethod
    def _load_label_encoder() -> tuple[Any, bool]:
        """Load ``label_encoder.pkl`` if present.  Optional artifact."""
        path = Path(GW_LABEL_ENCODER_PATH)
        if not path.exists():
            logger.warning(
                "Optional label encoder not found at %s — continuing without it.", path
            )
            return None, False

        try:
            encoder = joblib.load(path)
        except Exception as exc:
            raise ArtifactValidationError(
                "label_encoder.pkl",
                f"Failed to deserialize label encoder: {exc}",
            ) from exc

        logger.info("Label encoder loaded: %s", type(encoder).__name__)
        return encoder, True

    # ------------------------------------------------------------------
    # Private: cross-artifact validation
    # ------------------------------------------------------------------

    def _validate_feature_alignment(self) -> None:
        """Ensure ``model.feature_names_in_`` == ``feature_list.json``."""
        model_features: Optional[List[str]] = getattr(
            self._model, "feature_names_in_", None
        )

        if model_features is None:
            # Some sklearn estimators (e.g., wrapped in a Pipeline) may not
            # expose ``feature_names_in_``.  Log a warning but allow loading.
            logger.warning(
                "Model does not expose 'feature_names_in_'. "
                "Skipping feature alignment check — relying on feature_list.json."
            )
            return

        model_features_list = list(model_features)

        if model_features_list != self._feature_list:
            logger.error(
                "FEATURE SCHEMA MISMATCH — model has %d features, "
                "feature_list.json has %d features.",
                len(model_features_list),
                len(self._feature_list),
            )
            raise FeatureSchemaMismatchError(model_features_list, self._feature_list)

        logger.info("Feature alignment verified: %d features match.", len(self._feature_list))

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _assert_ready(self) -> None:
        if not self._loaded or not self._validated:
            raise ModelNotReadyError()


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------
_loader_instance: Optional[GroundwaterStressModelLoader] = None
_instance_lock = threading.Lock()


def get_loader() -> GroundwaterStressModelLoader:
    """Return the global singleton ``GroundwaterStressModelLoader``.

    The loader is **not** automatically loaded — call ``loader.load()``
    explicitly during application startup.
    """
    global _loader_instance
    if _loader_instance is None:
        with _instance_lock:
            if _loader_instance is None:
                _loader_instance = GroundwaterStressModelLoader()
    return _loader_instance
