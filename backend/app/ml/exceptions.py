"""
Production exception hierarchy for Groundwater Stress Model artifacts.

All exceptions are intentionally kept separate from the legacy model_loader
exceptions so that the two subsystems can evolve independently.
"""


class ModelLoadError(Exception):
    """Raised when the production model file cannot be loaded from disk.

    Common triggers:
        - File missing or unreadable.
        - joblib/pickle deserialization failure.
        - Unexpected artifact structure.
    """

    def __init__(self, message: str = "Failed to load the production model artifact."):
        self.message = message
        super().__init__(self.message)


class ArtifactValidationError(Exception):
    """Raised when a supporting artifact fails structural validation.

    Covers:
        - feature_list.json  — invalid JSON or empty list.
        - model_metadata.json — missing required keys.
        - training_metrics.json — missing metric sections.
        - label_encoder.pkl  — deserialization failure.
    """

    def __init__(self, artifact: str, detail: str):
        self.artifact = artifact
        self.detail = detail
        self.message = f"Artifact validation failed for '{artifact}': {detail}"
        super().__init__(self.message)


class FeatureSchemaMismatchError(Exception):
    """Raised when the model's trained feature schema does not match feature_list.json.

    This is a hard-stop error — the application MUST NOT serve predictions
    when features are misaligned.
    """

    def __init__(self, model_features: list, expected_features: list):
        self.model_features = model_features
        self.expected_features = expected_features

        missing = set(expected_features) - set(model_features)
        extra = set(model_features) - set(expected_features)

        parts: list[str] = ["Feature schema mismatch detected."]
        if missing:
            parts.append(f"Missing from model: {sorted(missing)}")
        if extra:
            parts.append(f"Extra in model: {sorted(extra)}")
        if not missing and not extra:
            # Same set but different order
            parts.append("Feature order differs between model and feature_list.json.")

        self.message = " ".join(parts)
        super().__init__(self.message)


class ModelNotReadyError(Exception):
    """Raised when a caller attempts to use the model before it has been loaded and validated.

    Indicates that ``GroundwaterStressModelLoader.load()`` has not yet been
    called, or that a previous load attempt failed.
    """

    def __init__(self, message: str = "Groundwater stress model is not loaded and validated."):
        self.message = message
        super().__init__(self.message)


class HistoricalContextUnavailableError(Exception):
    """Raised when required historical telemetry is missing for feature reconstruction.

    The production model was trained on real historical lag and rolling
    features computed from station-level 6-hourly time series.  When
    this data is unavailable and fallback estimation is disabled
    (the default in production), inference MUST NOT proceed.

    The caller should either:
        - Supply the historical values from the database / sensor cache.
        - Explicitly enable ``allow_fallback_estimates=True`` (non-default).
        - Return a clear response indicating prediction is unavailable.
    """

    def __init__(self, missing_fields: list[str]):
        self.missing_fields = missing_fields
        self.message = (
            f"Historical telemetry required but unavailable. "
            f"Missing fields: {missing_fields}. "
            f"The model was trained on real historical data — predictions "
            f"cannot be produced without it. To override, set "
            f"allow_fallback_estimates=True (not recommended for production)."
        )
        super().__init__(self.message)


class FeatureReconstructionError(Exception):
    """Raised when the feature builder cannot reconstruct a valid vector."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)


class FeatureValidationError(Exception):
    """Raised when the reconstructed feature vector fails validation."""

    def __init__(self, issues: list[str]):
        self.issues = issues
        self.message = (
            f"Feature validation failed with {len(issues)} issue(s): "
            + "; ".join(issues)
        )
        super().__init__(self.message)


class PredictionError(Exception):
    """Raised when groundwater stress prediction execution or output validation fails."""

    def __init__(self, message: str = "Groundwater stress model prediction failed."):
        self.message = message
        super().__init__(self.message)


