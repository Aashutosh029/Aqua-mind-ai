"""
FastAPI Router for Production Groundwater Stress Prediction API.

Module: backend/app/api/groundwater_prediction.py
Model:  AquaMind_GW_Model_v1.0

Endpoints
─────────
• POST /api/v1/groundwater/predict
  Executes Groundwater Stress Classification model prediction.

• GET /api/v1/groundwater/model/status
  Returns production model loading & readiness status.

This API layer is strictly an orchestrator: no feature engineering or
ML business logic exists inside this router. All inference is delegated
to GroundwaterPredictionService and GroundwaterStressModelLoader.
"""

import logging
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status

from app.ml.exceptions import (
    FeatureReconstructionError,
    FeatureSchemaMismatchError,
    HistoricalContextUnavailableError,
    ModelNotReadyError,
    PredictionError,
)
from app.ml.groundwater_stress_loader import (
    GroundwaterStressModelLoader,
    get_loader as get_gw_stress_loader,
)
from app.ml.prediction_service import (
    GroundwaterPredictionService,
    get_prediction_service as get_gw_prediction_service,
)
from app.schemas.groundwater_prediction import (
    GroundwaterModelStatusResponse,
    GroundwaterPredictionRequest,
    GroundwaterPredictionResponse,
    ModelInfoSchema,
)

logger = logging.getLogger("aquamind.api.groundwater_prediction")

router = APIRouter(
    prefix="/groundwater",
    tags=["Groundwater Prediction"],
)


@router.post(
    "/predict",
    response_model=GroundwaterPredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Predict Groundwater Stress Classification",
    description=(
        "Executes machine learning inference using **AquaMind_GW_Model_v1.0** "
        "to classify groundwater stress into one of four categories: "
        "**Safe**, **Semi-Critical**, **Critical**, or **Over-Exploited**.\n\n"
        "**Automated Telemetry Retrieval:** Callers are only required to provide physical "
        "location parameters (`latitude`, `longitude`, `rl_msl`), `district`, `current_depth`, "
        "and `datetime`. Historical telemetry features (`lag_6h`, `lag_24h`, `lag_7d`, "
        "`lag_30d`, `rolling_7d_mean`, `rolling_30d_mean`, `rolling_30d_std`) are automatically "
        "retrieved and constructed from the backend database via `HistoricalTelemetryService`.\n\n"
        "**Backward Compatibility:** Telemetry fields can still be manually supplied by legacy callers "
        "to override automatic database lookup (`telemetry_source: client`). Set `allow_fallback_estimates=true` "
        "to allow fallback estimations when database telemetry is unavailable."
    ),
    responses={
        200: {
            "description": "Successful prediction response",
            "model": GroundwaterPredictionResponse,
        },
        422: {
            "description": "Unprocessable Entity — Request validation error or missing required historical telemetry in database",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Historical telemetry required but unavailable. Missing fields: ['lag_6h', 'lag_24h', 'lag_7d', 'lag_30d']."
                    }
                }
            },
        },
        500: {
            "description": "Internal Server Error — Model execution failure or feature schema mismatch",
            "content": {
                "application/json": {
                    "example": {"detail": "Failed to execute groundwater stress prediction."}
                }
            },
        },
        503: {
            "description": "Service Unavailable — Production model artifact is not loaded or ready",
            "content": {
                "application/json": {
                    "example": {"detail": "Groundwater stress model is not ready. Service unavailable."}
                }
            },
        },
    },
)
def predict_groundwater_stress(
    request: GroundwaterPredictionRequest,
    prediction_service: GroundwaterPredictionService = Depends(get_gw_prediction_service),
) -> GroundwaterPredictionResponse:
    """Orchestrate Groundwater Stress Classification prediction."""
    try:
        payload: Dict[str, Any] = request.model_dump()
        allow_fallback: bool = bool(request.allow_fallback_estimates)

        # Delegate prediction execution to GroundwaterPredictionService
        result = prediction_service.predict(
            payload,
            allow_fallback_estimates=allow_fallback,
        )

        model_meta = result.get("model", {})
        model_name = result.get("model_name", model_meta.get("name", "AquaMind_GW_Model_v1.0"))
        model_version = result.get("model_version", model_meta.get("version", "v1.0"))

        return GroundwaterPredictionResponse(
            prediction=result["prediction"],
            class_id=result["class_id"],
            confidence=result["confidence"],
            probabilities=result["probabilities"],
            telemetry_source=result.get("telemetry_source", "database"),
            telemetry_quality=result.get("telemetry_quality", "FULL"),
            fallback_used=result.get("fallback_used", False),
            model_name=model_name,
            model_version=model_version,
            prediction_timestamp=result["prediction_timestamp"],
            prediction_duration_ms=result.get("prediction_duration_ms"),
            model=ModelInfoSchema(
                name=model_name,
                version=model_version,
            ),
            recommendation=result.get("recommendation"),
            explanation=result.get("explanation"),
            action_plan=result.get("action_plan"),
        )

    except ModelNotReadyError as exc:
        logger.error("API Error [503 Service Unavailable]: %s", exc.message)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=exc.message,
        ) from exc

    except HistoricalContextUnavailableError as exc:
        logger.warning("API Warning [422 Unprocessable Entity]: %s", exc.message)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.message,
        ) from exc

    except FeatureReconstructionError as exc:
        logger.warning("API Warning [422 Unprocessable Entity]: %s", exc.message)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.message,
        ) from exc

    except FeatureSchemaMismatchError as exc:
        logger.error("API Error [500 Internal Server Error]: %s", exc.message)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal Model Error: {exc.message}",
        ) from exc

    except PredictionError as exc:
        logger.error("API Error [500 Internal Server Error]: %s", exc.message)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal Prediction Error: {exc.message}",
        ) from exc

    except Exception as exc:
        logger.exception("API Error [500 Unhandled Exception]: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while processing the prediction request.",
        ) from exc


@router.get(
    "/model/status",
    response_model=GroundwaterModelStatusResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Production Groundwater Model Status",
    description="Returns the loading, validation, and readiness status of the **AquaMind_GW_Model_v1.0** model artifact.",
    responses={
        200: {
            "description": "Model status and health metrics",
            "model": GroundwaterModelStatusResponse,
        }
    },
)
def get_groundwater_model_status(
    loader: GroundwaterStressModelLoader = Depends(get_gw_stress_loader),
) -> GroundwaterModelStatusResponse:
    """Return health & readiness status for the production groundwater stress model."""
    status_dict = loader.get_model_status()
    return GroundwaterModelStatusResponse(
        loaded=status_dict["loaded"],
        ready=status_dict["ready"],
        model_name=status_dict.get("model_name", "AquaMind_GW_Model_v1.0"),
        model_version=status_dict.get("model_version", "v1.0"),
        feature_count=status_dict.get("feature_count", 28),
        algorithm=status_dict.get("algorithm", "random_forest"),
        artifact_directory=status_dict.get("artifact_directory"),
        validation_passed=status_dict.get("validation_passed", True),
    )
