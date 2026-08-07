from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import numpy as np
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.district import District
from app.ml.exceptions import (
    FeatureReconstructionError,
    FeatureSchemaMismatchError,
    HistoricalContextUnavailableError,
    ModelNotReadyError,
    PredictionError,
)
from app.ml.feature_builder import GroundwaterFeatureBuilder
from app.ml.groundwater_stress_loader import (
    GroundwaterStressModelLoader,
    get_loader as get_gw_stress_loader,
)
from app.ml.historical_telemetry_service import (
    HistoricalTelemetryService,
    get_historical_telemetry_service,
)


logger = logging.getLogger("aquamind.ml.prediction_service")

# Class label mapping defined by Phase 3 & 8 specifications
CLASS_LABEL_MAP: Dict[int, str] = {
    0: "Safe",
    1: "Semi-Critical",
    2: "Critical",
    3: "Over-Exploited",
}


class GroundwaterPredictionService:
    """Production Prediction Service for Groundwater Stress Classification.

    Provides a clean, thread-safe interface to execute model predictions using
    the loaded AquaMind_GW_Model_v1.0 artifact. Automatically orchestrates
    HistoricalTelemetryService to retrieve missing lag/rolling features when needed.
    """

    def __init__(
        self,
        loader: Optional[GroundwaterStressModelLoader] = None,
        telemetry_service: Optional[HistoricalTelemetryService] = None,
    ) -> None:
        self._loader = loader or get_gw_stress_loader()
        self._telemetry_service = (
            telemetry_service or get_historical_telemetry_service()
        )

    def predict(
        self,
        input_data: Dict[str, Any],
        *,
        db: Optional[AsyncSession] = None,
        allow_fallback_estimates: bool = False,
    ) -> Dict[str, Any]:
        """Execute groundwater stress classification prediction.

        Parameters
        ----------
        input_data : dict
            Input dictionary containing physical coordinates, timestamp,
            current depth, and optional historical lag/rolling telemetry.
        db : AsyncSession, optional
            Active database session used to automatically retrieve historical
            telemetry when lag/rolling fields are omitted by the caller.
        allow_fallback_estimates : bool, default False
            When False (strict production default), missing lag/rolling telemetry
            raises ``HistoricalContextUnavailableError``. When True, fallback
            estimation using current_depth is enabled.

        Returns
        -------
        dict
            Structured prediction response.
        """
        import asyncio

        async def _predict_async():
            start_time = time.perf_counter()
            logger.info("Groundwater stress prediction request received.")

            # Make a local shallow copy to prevent modifying caller's dictionary in-place
            input_dict = input_data.copy()

            # Step 1: Ensure model is loaded and ready
            if not self._loader.is_ready:
                logger.error("Prediction attempted before model loader is ready.")
                raise ModelNotReadyError(
                    "Groundwater stress model is not loaded. Ensure loader.load() "
                    "is executed at backend startup."
                )

            # Step 1 (continued): Validate request structure
            required_fields = ["latitude", "longitude", "rl_msl"]
            missing_fields = [f for f in required_fields if input_dict.get(f) is None]
            if missing_fields:
                raise FeatureReconstructionError(f"Missing required fields: {missing_fields}")

            try:
                # Step 2: Check if historical telemetry fields are provided manually (backward compatibility)
                telemetry_fields = [
                    "lag_6h", "lag_24h", "lag_7d", "lag_30d",
                    "rolling_7d_mean", "rolling_30d_mean", "rolling_30d_std"
                ]
                has_provided_telemetry = any(input_dict.get(f) is not None for f in telemetry_fields)
                is_telemetry_missing = not has_provided_telemetry

                telemetry_source = "client"
                quality_grade = "FULL"
                fallback_used = False
                telemetry_duration_ms = 0.0

                db_context = None
                db_to_use = db

                # Step 3: Auto-Retrieve Historical Telemetry if missing
                if is_telemetry_missing:
                    if db_to_use is None:
                        from app.database.session import AsyncSessionLocal
                        db_context = AsyncSessionLocal()
                        db_to_use = db_context

                    district_id = input_dict.get("district_id")
                    district_name = str(input_dict.get("district", "Nagaur")).strip()

                    if not district_id:
                        district_id = await self._resolve_district_id(db_to_use, district_name)

                    if district_id:
                        telemetry_res = await self._telemetry_service.get_historical_features(
                            db=db_to_use,
                            district_id=district_id,
                            prediction_datetime=input_dict.get("datetime"),
                            current_depth=input_dict.get("current_depth"),
                            allow_fallback_estimates=allow_fallback_estimates,
                        )

                        # Update input_dict with auto-computed telemetry values
                        t_features = telemetry_res.features.to_dict()
                        for feat_key, feat_val in t_features.items():
                            if input_dict.get(feat_key) is None:
                                input_dict[feat_key] = feat_val

                        telemetry_source = "database" if not telemetry_res.fallback.fallback_used else "fallback"
                        quality_grade = telemetry_res.quality.quality_grade
                        fallback_used = telemetry_res.fallback.fallback_used
                        telemetry_duration_ms = telemetry_res.execution_duration_ms

                        if quality_grade == "DEGRADED":
                            logger.warning(
                                "[TELEMETRY_QUALITY] Warning: historical telemetry quality is DEGRADED for district='%s' (id=%d)",
                                district_name,
                                district_id,
                        )

                        logger.info(
                            "[TELEMETRY_RETRIEVAL] duration_ms=%.2f quality='%s' fallback_activated=%s district_id=%d",
                            telemetry_duration_ms,
                            quality_grade,
                            fallback_used,
                            district_id
                        )
                    else:
                        logger.warning("District '%s' could not be resolved to ID.", district_name)
                else:
                    logger.info("Manual telemetry provided by caller — skipping database auto-fetch.")

                # Step 4: Build complete feature vector (exactly one feature reconstruction path)
                builder = GroundwaterFeatureBuilder(
                    allow_fallback_estimates=allow_fallback_estimates
                )
                feature_df = builder.build(input_dict)

                # Step 5: Validate feature schema
                self._loader.validate_feature_order(list(feature_df.columns))

                # Step 6: Run prediction (Model Inference)
                model = self._loader.model
                raw_pred = model.predict(feature_df)
                raw_proba = model.predict_proba(feature_df)

                # Step 7: Probability & Output Validation
                probs_vector = raw_proba[0]
                class_id = int(raw_pred[0])

                self._validate_prediction_output(class_id, probs_vector)

                # Step 8: Class Mapping & Return prediction response
                predicted_label = CLASS_LABEL_MAP[class_id]
                confidence = float(np.max(probs_vector))

                probabilities_dict = {
                    CLASS_LABEL_MAP[i]: float(probs_vector[i])
                    for i in range(len(CLASS_LABEL_MAP))
                }

                duration_s = time.perf_counter() - start_time
                duration_ms = round(duration_s * 1000.0, 2)
                timestamp_iso = datetime.now(timezone.utc).isoformat()

                from app.services.recommendation_service import recommendation_service
                from app.services.explanation_service import explanation_service
                from app.services.action_plan_service import action_plan_service

                explanation_schema = explanation_service.explain_prediction(
                    model=model,
                    feature_dataframe=feature_df,
                    predicted_label=predicted_label,
                    confidence=confidence
                )
                rec_schema = recommendation_service.generate_groundwater_recommendation(
                    prediction=predicted_label,
                    district=input_dict.get("district"),
                    season=input_dict.get("season"),
                    confidence_level=explanation_schema.confidence_level,
                    telemetry_quality=quality_grade,
                )
                action_plan_schema = action_plan_service.generate_action_plan(predicted_label)

                response = {
                    "prediction": predicted_label,
                    "class_id": class_id,
                    "confidence": round(confidence, 4),
                    "prediction_timestamp": timestamp_iso,
                    "prediction_duration_ms": duration_ms,
                    "telemetry_source": telemetry_source,
                    "telemetry_quality": quality_grade,
                    "fallback_used": fallback_used,
                    "model_version": self._loader.model_version,
                    "probabilities": {
                        k: round(v, 4) for k, v in probabilities_dict.items()
                    },
                    "model": {
                        "name": self._loader.model_name,
                        "version": self._loader.model_version,
                    },
                    "recommendation": rec_schema.model_dump(),
                    "explanation": explanation_schema.model_dump(),
                    "action_plan": action_plan_schema.model_dump(),
                }

                logger.info(
                    "[PREDICTION] duration_ms=%.2f result='%s' (class_id=%d) confidence=%.4f source='%s' grade='%s' model_version='%s'",
                    duration_ms,
                    predicted_label,
                    class_id,
                    confidence,
                    telemetry_source,
                    quality_grade,
                    self._loader.model_version,
                )

                return response

            except (
                ModelNotReadyError,
                HistoricalContextUnavailableError,
                FeatureReconstructionError,
                FeatureSchemaMismatchError,
            ):
                # Re-raise known domain exceptions without masking
                raise
            except Exception as exc:
                logger.exception("Unexpected error occurred during prediction: %s", exc)
                raise PredictionError(
                    f"Failed to execute groundwater stress prediction: {exc}"
                ) from exc
            finally:
                if db_context is not None:
                    await db_context.close()

        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop is not None and loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                return executor.submit(asyncio.run, _predict_async()).result()
        else:
            return asyncio.run(_predict_async())

    # ------------------------------------------------------------------
    # Internal Validation Helpers
    # ------------------------------------------------------------------

    @staticmethod
    async def _resolve_district_id(db: AsyncSession, district_name: str) -> Optional[int]:
        """Resolve numeric district ID from district name string."""
        if not district_name:
            return None
        try:
            stmt = select(District.id).filter(
                func.lower(District.district_name) == district_name.strip().lower()
            )
            result = await db.execute(stmt)
            return result.scalar_one_or_none()
        except Exception as exc:
            logger.warning("Failed to resolve district_id for name '%s': %s", district_name, exc)
            return None

    @staticmethod
    def _validate_prediction_output(class_id: int, probs: np.ndarray) -> None:
        """Validate raw model prediction output for mathematical integrity."""
        # Validate class_id range
        if class_id not in CLASS_LABEL_MAP:
            raise PredictionError(
                f"Predicted class ID {class_id} is invalid. Expected one of "
                f"{list(CLASS_LABEL_MAP.keys())}."
            )

        # Validate probability array shape/length
        if len(probs) != len(CLASS_LABEL_MAP):
            raise PredictionError(
                f"Probability vector length mismatch. Expected {len(CLASS_LABEL_MAP)} "
                f"classes, got {len(probs)}."
            )

        # Validate probability bounds [0.0, 1.0]
        if np.any(probs < 0.0) or np.any(probs > 1.0):
            raise PredictionError("Probability values out of valid [0.0, 1.0] bounds.")

        # Validate probability sum ≈ 1.0
        prob_sum = float(np.sum(probs))
        if not math_approx_equal(prob_sum, 1.0, abs_tol=1e-3):
            raise PredictionError(
                f"Probability distribution does not sum to 1.0 (sum={prob_sum:.6f})."
            )


def math_approx_equal(a: float, b: float, abs_tol: float = 1e-3) -> bool:
    """Utility to check float equality within absolute tolerance."""
    return abs(a - b) <= abs_tol


# Singleton instance accessor
_prediction_service_instance: Optional[GroundwaterPredictionService] = None


def get_prediction_service() -> GroundwaterPredictionService:
    """Return singleton instance of GroundwaterPredictionService."""
    global _prediction_service_instance
    if _prediction_service_instance is None:
        _prediction_service_instance = GroundwaterPredictionService()
    return _prediction_service_instance
