from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    health, auth, users, district, crop, weather, groundwater,
    groundwater_prediction, diagnosis, recommendation, sensors, ponds, maps, ai_reports
)
from app.core.exceptions import setup_exception_handlers
from app.core.config import settings
from app.schemas.crop_prediction import CropPredictionRequest, CropPredictionResponse
from app.services.crop_prediction_service import (
    crop_prediction_service,
    CropPredictionServiceError,
    PredictionFailedError
)
from app.ml.groundwater_stress_loader import get_loader as get_gw_stress_loader
from app.core.logger import logger

# Initialize FastAPI app
app = FastAPI(
    title="AquaMind AI Backend",
    version="1.0.0",
    description="AquaMind AI - Intelligent Rajasthan Decision Support Engine API",
    license_info={
        "name": "Apache 2.0",
        "url": "https://www.apache.org/licenses/LICENSE-2.0.html",
    },
)

# Setup global exception handlers
setup_exception_handlers(app)

# Pre-load ML models during startup
@app.on_event("startup")
def startup_event():
    # --- Crop Prediction Model (legacy) ---
    try:
        logger.info("Initializing and pre-loading Crop Prediction ML Model on startup...")
        crop_prediction_service.ensure_model_loaded()
    except Exception as e:
        logger.error(f"Failed to load Crop ML model on startup: {e}")

    # --- Groundwater Stress Model (production v1.0) ---
    # Hard failure: if validation fails the app MUST NOT start.
    logger.info("Loading production Groundwater Stress Model …")
    gw_loader = get_gw_stress_loader()
    gw_loader.load()
    status = gw_loader.get_model_status()
    logger.info(
        "GW Stress Model status — loaded=%s  ready=%s  version=%s  features=%d  time=%.3fs",
        status["loaded"],
        status["ready"],
        status["model_version"],
        status["feature_count"],
        status.get("load_duration_s", 0),
    )

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

@app.get("/")
def read_root():
    return {"message": "Welcome to the AquaMind AI API"}

# Register Routers with centralized v1 prefixing
app.include_router(health.router)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(district.router, prefix="/api/v1")
app.include_router(crop.router, prefix="/api/v1")
app.include_router(weather.router, prefix="/api/v1")
app.include_router(groundwater_prediction.router, prefix="/api/v1")
app.include_router(groundwater.router, prefix="/api/v1")
app.include_router(diagnosis.router, prefix="/api/v1")
app.include_router(recommendation.router, prefix="/api/v1")
app.include_router(sensors.router, prefix="/api/v1")
app.include_router(ponds.router, prefix="/api/v1")
app.include_router(maps.router, prefix="/api/v1")
app.include_router(ai_reports.router, prefix="/api/v1")

# Legacy endpoint for backward compatibility (unversioned predict route)
@app.post(
    "/api/crop/predict",
    response_model=CropPredictionResponse,
    include_in_schema=False
)
def legacy_predict_crop(request: CropPredictionRequest):
    """Legacy crop prediction endpoint."""
    try:
        return crop_prediction_service.predict(request)
    except PredictionFailedError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except CropPredictionServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal error occurred while processing the prediction request."
        )
