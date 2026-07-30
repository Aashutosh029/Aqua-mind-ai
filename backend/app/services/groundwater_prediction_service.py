"""
Groundwater Prediction Application Service Layer.

Handles database/dataset historical level retrieval, calls automatic feature engineering,
and executes GroundwaterPredictor inference.
"""

import datetime
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ml.groundwater_predictor import GroundwaterPredictor
from app.schemas.groundwater_prediction import GroundwaterPredictionRequest, GroundwaterPredictionResponse

logger = logging.getLogger("GroundwaterPredictionService")


class GroundwaterPredictionService:
    """
    Singleton Application Service for Groundwater Level Predictions.
    """

    _instance: Optional["GroundwaterPredictionService"] = None

    def __new__(cls) -> "GroundwaterPredictionService":
        if cls._instance is None:
            cls._instance = super(GroundwaterPredictionService, cls).__new__(cls)
            cls._instance.predictor = GroundwaterPredictor()
            cls._instance._dataset_cache: Optional[pd.DataFrame] = None
        return cls._instance

    def ensure_model_loaded(self) -> None:
        """Ensure predictor model is initialized."""
        if not self.predictor._is_initialized:
            self.predictor.initialize()

    def _get_dataset_cache(self) -> pd.DataFrame:
        """Lazy load clean groundwater dataset cache."""
        if self._dataset_cache is None:
            try:
                base_dir = Path(__file__).resolve().parent.parent.parent
                clean_csv = base_dir / "data" / "processed" / "groundwater" / "groundwater_clean.csv"
                if not clean_csv.exists():
                    clean_csv = base_dir.parent / "data" / "processed" / "groundwater" / "groundwater_clean.csv"

                if clean_csv.exists():
                    df = pd.read_csv(clean_csv)
                    self._dataset_cache = df
                    logger.info(f"Loaded {len(df)} historical observations into dataset cache.")
                else:
                    self._dataset_cache = pd.DataFrame()
            except Exception as e:
                logger.warning(f"Could not load dataset cache: {e}")
                self._dataset_cache = pd.DataFrame()

        return self._dataset_cache

    def _fetch_historical_levels_from_cache(self, district: str, station: Optional[str] = None) -> List[float]:
        """Fetch historical water levels from dataset cache ordered chronologically (most recent first)."""
        df = self._get_dataset_cache()
        if df.empty:
            return []

        try:
            filtered = pd.DataFrame()
            if station and "station" in df.columns:
                filtered = df[df["station"].astype(str).str.upper() == str(station).upper()]

            if filtered.empty and "district" in df.columns:
                filtered = df[df["district"].astype(str).str.title() == str(district).title()]

            if filtered.empty:
                return []

            if "year" in filtered.columns and "month" in filtered.columns:
                filtered = filtered.sort_values(by=["year", "month"], ascending=[False, False])
            elif "observation_date" in filtered.columns:
                filtered = filtered.sort_values(by="observation_date", ascending=False)

            target_col = "water_level_m_bgl" if "water_level_m_bgl" in filtered.columns else ("groundwater_level" if "groundwater_level" in filtered.columns else None)
            if target_col and target_col in filtered.columns:
                levels = filtered[target_col].dropna().tolist()
                return [float(x) for x in levels[:10]]
        except Exception as e:
            logger.warning(f"Error extracting historical levels from cache: {e}")

        return []

    async def fetch_historical_levels(
        self,
        district: str,
        station: Optional[str] = None,
        db: Optional[AsyncSession] = None
    ) -> List[float]:
        """Fetch historical water level levels from Database or Dataset Cache."""
        if db is not None:
            try:
                from app.models.groundwater import GroundwaterRecord
                stmt = select(GroundwaterRecord.water_level_m_bgl)
                if station:
                    stmt = stmt.where(GroundwaterRecord.station == station)
                else:
                    stmt = stmt.where(GroundwaterRecord.district == district)

                stmt = stmt.order_by(GroundwaterRecord.measurement_date.desc()).limit(10)
                result = await db.execute(stmt)
                db_levels = [float(row[0]) for row in result.all() if row[0] is not None]
                if db_levels:
                    return db_levels
            except Exception as e:
                logger.warning(f"Database query for historical groundwater levels failed: {e}. Falling back to dataset cache.")

        return self._fetch_historical_levels_from_cache(district=district, station=station)

    async def predict(
        self,
        request: GroundwaterPredictionRequest,
        db: Optional[AsyncSession] = None
    ) -> GroundwaterPredictionResponse:
        """Process prediction request."""
        self.ensure_model_loaded()

        raw_dict = request.model_dump(exclude_unset=False)
        district = request.district
        station = request.station

        hist_levels = await self.fetch_historical_levels(district=district, station=station, db=db)
        prediction_val = self.predictor.predict_single(sample=raw_dict, historical_levels=hist_levels)

        now_str = datetime.datetime.now(datetime.timezone.utc).isoformat()

        return GroundwaterPredictionResponse(
            status="success",
            predicted_groundwater_level=prediction_val,
            unit="meters bgl",
            district=district,
            station=station,
            model_name="AquaMind_Groundwater_GB_v1",
            prediction_timestamp=now_str,
            input_received={
                "district": district,
                "station": station,
                "data_acquisition_time": request.data_acquisition_time
            },
            message="Groundwater level prediction generated successfully"
        )


groundwater_prediction_service = GroundwaterPredictionService()
