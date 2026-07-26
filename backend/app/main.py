from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    health, auth, users, district, crop, weather, groundwater,
    diagnosis, recommendation, sensors, ponds, maps, ai_reports
)
from app.core.exceptions import setup_exception_handlers
from app.core.config import settings
from app.schemas.crop_prediction import CropPredictionRequest, CropPredictionResponse
from app.services.crop_prediction_service import (
    crop_prediction_service,
    CropPredictionServiceError,
    PredictionFailedError
)
from app.core.logger import logger

# Initialize FastAPI app
app = FastAPI(title="AquaMind AI Backend", version="1.0.0")

# Setup global exception handlers
setup_exception_handlers(app)

# Pre-load the lazy loaded ML model during startup
@app.on_event("startup")
def startup_event():
    try:
        logger.info("Initializing and pre-loading Crop Prediction ML Model on startup...")
        crop_prediction_service.ensure_model_loaded()
    except Exception as e:
        logger.error(f"Failed to load ML model on startup: {e}")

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
