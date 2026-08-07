"""
Production Historical Telemetry Service for AquaMind AI.

Module: backend/app/ml/historical_telemetry_service.py
Model:  AquaMind_GW_Model_v1.0 (Phase 12.2)

Responsibilities
───────────────
• Retrieves historical groundwater observations from PostgreSQL via GroundwaterRepository.
• Deduplicates, orders, and filters historical time-series observations.
• Computes lag features (lag_6h, lag_24h, lag_7d, lag_30d) via nearest-neighbor temporal matching.
• Computes rolling statistics (rolling_7d_mean, rolling_30d_mean, rolling_30d_std).
• Assesses historical telemetry quality (FULL, SUFFICIENT, DEGRADED, INSUFFICIENT).
• Exposes a clean, framework-independent API (no FastAPI dependencies) using plain dataclasses.

This service does NOT perform model inference and does NOT modify FeatureBuilder formulas.
"""

from __future__ import annotations

import logging
import math
import time
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple, Union

from sqlalchemy.ext.asyncio import AsyncSession

from app.ml.exceptions import (
    FeatureReconstructionError,
    HistoricalContextUnavailableError,
)
from app.repositories.groundwater_repository import (
    GroundwaterRepository,
    groundwater_repository,
)

logger = logging.getLogger("aquamind.ml.historical_telemetry_service")

# ─────────────────────────────────────────────────────────────────────────────
# Dataclass Result Structures
# ─────────────────────────────────────────────────────────────────────────────


@dataclass
class TelemetryFeatures:
    """Dataclass holding computed lag and rolling telemetry features."""

    lag_6h: Optional[float]
    lag_24h: Optional[float]
    lag_7d: Optional[float]
    lag_30d: Optional[float]
    rolling_7d_mean: Optional[float]
    rolling_30d_mean: Optional[float]
    rolling_30d_std: float

    def to_dict(self) -> Dict[str, Optional[float]]:
        return asdict(self)


@dataclass
class HistoryQualityReport:
    """Quality evaluation metrics for retrieved historical telemetry context."""

    quality_grade: str  # FULL, SUFFICIENT, DEGRADED, INSUFFICIENT
    observations_found: int
    coverage_pct: float
    duplicate_count: int
    sentinel_count: int
    missing_lags: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class FallbackMetadata:
    """Metadata regarding repository recency fallback activation."""

    fallback_used: bool
    requested_start_date: str
    requested_end_date: str
    actual_start_date: Optional[str]
    actual_end_date: Optional[str]
    observation_count: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class HistorySummary:
    """Summary metrics of historical water table depth observations."""

    district_id: int
    observation_count: int
    min_depth: float
    max_depth: float
    mean_depth: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TelemetryResult:
    """Complete, structured output returned by HistoricalTelemetryService."""

    features: TelemetryFeatures
    quality: HistoryQualityReport
    fallback: FallbackMetadata
    summary: HistorySummary
    execution_duration_ms: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "features": self.features.to_dict(),
            "quality": self.quality.to_dict(),
            "fallback": self.fallback.to_dict(),
            "summary": self.summary.to_dict(),
            "execution_duration_ms": self.execution_duration_ms,
        }


# ─────────────────────────────────────────────────────────────────────────────
# Helper Functions
# ─────────────────────────────────────────────────────────────────────────────


def _parse_datetime_arg(value: Optional[Union[str, datetime, date]]) -> datetime:
    """Coerce input into a naive UTC datetime."""
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time().replace(hour=12))
    if isinstance(value, str) and value.strip():
        val = value.strip()
        for fmt in ("%d-%m-%Y %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                return datetime.strptime(val, fmt)
            except ValueError:
                continue
        try:
            return datetime.fromisoformat(val.replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            pass
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ─────────────────────────────────────────────────────────────────────────────
# HistoricalTelemetryService Implementation
# ─────────────────────────────────────────────────────────────────────────────


class HistoricalTelemetryService:
    """Service responsible for retrieving and computing historical telemetry features.

    Thread-safe and framework-independent pure Python service. Uses
    GroundwaterRepository to execute optimized B-tree queries and computes
    lags, rolling averages, quality metrics, and fallback metadata.
    """

    def __init__(self, repo: Optional[GroundwaterRepository] = None) -> None:
        self._repo = repo or groundwater_repository

    async def get_historical_features(
        self,
        db: AsyncSession,
        district_id: int,
        prediction_datetime: Optional[Union[str, datetime, date]] = None,
        current_depth: Optional[float] = None,
        *,
        allow_fallback_estimates: bool = False,
    ) -> TelemetryResult:
        """Retrieve historical telemetry and compute prediction-ready lag/rolling features.

        Parameters
        ----------
        db : AsyncSession
            Active async database session.
        district_id : int
            Numeric ID of target district (must be > 0).
        prediction_datetime : str, datetime, date, optional
            Target observation datetime. Defaults to current UTC datetime.
        current_depth : float, optional
            Current water level depth in meters bgl (used for fallback if needed).
        allow_fallback_estimates : bool, default False
            If False (strict production default), raises
            HistoricalContextUnavailableError when historical quality is INSUFFICIENT.

        Returns
        -------
        TelemetryResult
            Dataclass containing features, quality report, fallback metadata, and summary.

        Raises
        ------
        FeatureReconstructionError
            If district_id is invalid.
        HistoricalContextUnavailableError
            If history is INSUFFICIENT and fallback mode is disabled.
        """
        start_time = time.perf_counter()

        if not district_id or district_id <= 0:
            raise FeatureReconstructionError(
                f"Invalid district_id '{district_id}'. Expected positive integer."
            )

        obs_dt = _parse_datetime_arg(prediction_datetime)
        end_date = obs_dt.date()
        start_date = end_date - timedelta(days=45)

        logger.info(
            "Fetching historical telemetry — district_id=%d requested_range=[%s to %s]",
            district_id,
            start_date,
            end_date,
        )

        # Step 1: Historical Retrieval via GroundwaterRepository ONLY
        records, repo_meta = await self._repo.get_history_by_district_and_date_range(
            db=db,
            district_id=district_id,
            start_date=start_date,
            end_date=end_date,
            limit=200,
            enable_recency_fallback=True,
        )

        fallback_used = bool(repo_meta.get("fallback_used", False))
        if fallback_used:
            logger.info(
                "Repository recency fallback activated — district_id=%d actual_range=[%s to %s]",
                district_id,
                repo_meta.get("actual_start_date"),
                repo_meta.get("actual_end_date"),
            )

        # Step 2: Clean, Deduplicate & Order Time Series
        clean_obs, duplicates_count, sentinels_count = self._clean_and_deduplicate(records)

        # Step 3: Assess Data Quality
        quality = self._assess_quality(
            obs_count=len(clean_obs),
            fallback_used=fallback_used,
            duplicates_count=duplicates_count,
            sentinels_count=sentinels_count,
        )

        # Strict Mode Guard: If quality INSUFFICIENT and fallback disabled, raise error
        if quality.quality_grade == "INSUFFICIENT" and not allow_fallback_estimates:
            logger.error(
                "Insufficient historical context for district_id=%d (found %d obs). "
                "Strict mode active — rejecting prediction.",
                district_id,
                len(clean_obs),
            )
            missing = ["lag_6h", "lag_24h", "lag_7d", "lag_30d"]
            raise HistoricalContextUnavailableError(missing)

        # Step 4: Compute Lag & Rolling Telemetry Features
        features, missing_lags = self._compute_telemetry_features(
            clean_obs, obs_dt, current_depth, allow_fallback=allow_fallback_estimates
        )
        quality.missing_lags = missing_lags

        # Step 5: Compute Summary Statistics
        summary = self._compute_summary(district_id, clean_obs, current_depth)

        # Step 6: Construct Fallback Metadata
        fallback_meta = FallbackMetadata(
            fallback_used=fallback_used,
            requested_start_date=repo_meta.get("requested_start_date", str(start_date)),
            requested_end_date=repo_meta.get("requested_end_date", str(end_date)),
            actual_start_date=repo_meta.get("actual_start_date"),
            actual_end_date=repo_meta.get("actual_end_date"),
            observation_count=repo_meta.get("observation_count", len(clean_obs)),
        )

        duration_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

        logger.info(
            "Historical telemetry completed — district_id=%d obs=%d grade=%s "
            "fallback=%s duration=%.2fms",
            district_id,
            len(clean_obs),
            quality.quality_grade,
            fallback_used,
            duration_ms,
        )

        return TelemetryResult(
            features=features,
            quality=quality,
            fallback=fallback_meta,
            summary=summary,
            execution_duration_ms=duration_ms,
        )

    # ------------------------------------------------------------------
    # Internal Time-Series Processing Methods
    # ------------------------------------------------------------------

    @staticmethod
    def _clean_and_deduplicate(
        records: List[Any],
    ) -> Tuple[List[Tuple[datetime, float]], int, int]:
        """Clean, deduplicate, and sort raw database records chronologically.

        Returns (clean_list_of_tuples, duplicate_count, sentinel_count).
        Each clean tuple is (observation_datetime, depth_positive_m_bgl).
        """
        raw_tuples: List[Tuple[datetime, float]] = []
        sentinels = 0

        for r in records:
            wl = r.water_level
            # Exclude sentinel hardware error values (water_level <= -100.0)
            if wl <= -100.0 or math.isnan(wl) or math.isinf(wl):
                sentinels += 1
                continue

            # Convert water_level to positive depth below ground level (m bgl)
            depth = abs(float(wl))

            # Derive synthetic intra-day timestamp if measurement_date is Date-only
            d_val = r.measurement_date
            if isinstance(d_val, date) and not isinstance(d_val, datetime):
                # Use ID modulo 4 to assign 6-hourly slots: 00:00, 06:00, 12:00, 18:00
                hour_slot = (r.id % 4) * 6
                obs_dt = datetime.combine(d_val, datetime.min.time().replace(hour=hour_slot))
            elif isinstance(d_val, datetime):
                obs_dt = d_val
            else:
                continue

            raw_tuples.append((obs_dt, depth))

        # Sort chronologically by timestamp
        raw_tuples.sort(key=lambda x: x[0])

        # Deduplicate identical timestamps (take mean depth if duplicate timestamps exist)
        dedup_map: Dict[datetime, List[float]] = {}
        for dt_item, depth_item in raw_tuples:
            dedup_map.setdefault(dt_item, []).append(depth_item)

        duplicates = len(raw_tuples) - len(dedup_map)
        clean_list: List[Tuple[datetime, float]] = [
            (dt_key, float(sum(val_list) / len(val_list)))
            for dt_key, val_list in dedup_map.items()
        ]
        clean_list.sort(key=lambda x: x[0])

        return clean_list, duplicates, sentinels

    @staticmethod
    def _assess_quality(
        obs_count: int,
        fallback_used: bool,
        duplicates_count: int,
        sentinels_count: int,
    ) -> HistoryQualityReport:
        """Evaluate data quality grade based on observation count and fallback status."""
        expected_ideal = 120  # 4 readings/day x 30 days
        coverage_pct = round(min(1.0, obs_count / expected_ideal) * 100.0, 2)

        if obs_count >= 80 and not fallback_used:
            grade = "FULL"
        elif obs_count >= 12 or (fallback_used and obs_count >= 12):
            grade = "SUFFICIENT"
        elif obs_count >= 4:
            grade = "DEGRADED"
        else:
            grade = "INSUFFICIENT"

        return HistoryQualityReport(
            quality_grade=grade,
            observations_found=obs_count,
            coverage_pct=coverage_pct,
            duplicate_count=duplicates_count,
            sentinel_count=sentinels_count,
            missing_lags=[],
        )

    def _compute_telemetry_features(
        self,
        observations: List[Tuple[datetime, float]],
        ref_dt: datetime,
        current_depth: Optional[float],
        *,
        allow_fallback: bool,
    ) -> Tuple[TelemetryFeatures, List[str]]:
        """Compute lag and rolling features using nearest-neighbor temporal matching."""
        missing_lags: List[str] = []

        if not observations:
            # Empty observations fallback
            proxy = current_depth if current_depth is not None else 0.0
            return TelemetryFeatures(
                lag_6h=proxy if allow_fallback else None,
                lag_24h=proxy if allow_fallback else None,
                lag_7d=proxy if allow_fallback else None,
                lag_30d=proxy if allow_fallback else None,
                rolling_7d_mean=proxy if allow_fallback else None,
                rolling_30d_mean=proxy if allow_fallback else None,
                rolling_30d_std=0.0,
            ), ["lag_6h", "lag_24h", "lag_7d", "lag_30d"]

        # Use the latest observation timestamp as anchor if ref_dt is outside range
        anchor_dt = ref_dt
        if observations and anchor_dt > observations[-1][0] + timedelta(days=5):
            anchor_dt = observations[-1][0]

        # ── 1. Nearest-Neighbor Lag Computations ──────────────────────
        # Target offsets and tolerance windows
        lag_specs = {
            "lag_6h": (anchor_dt - timedelta(hours=6), timedelta(hours=4)),
            "lag_24h": (anchor_dt - timedelta(hours=24), timedelta(hours=12)),
            "lag_7d": (anchor_dt - timedelta(days=7), timedelta(days=3)),
            "lag_30d": (anchor_dt - timedelta(days=30), timedelta(days=7)),
        }

        computed_lags: Dict[str, Optional[float]] = {}
        for lag_name, (target_dt, tolerance) in lag_specs.items():
            best_val = self._find_nearest_observation(observations, target_dt, tolerance)
            if best_val is None:
                missing_lags.append(lag_name)
                if allow_fallback and current_depth is not None:
                    best_val = current_depth
            computed_lags[lag_name] = best_val

        # ── 2. Rolling Statistics Computations ────────────────────────
        d7_cutoff = anchor_dt - timedelta(days=7)
        d30_cutoff = anchor_dt - timedelta(days=30)

        obs_7d = [val for dt_item, val in observations if d7_cutoff <= dt_item <= anchor_dt]
        obs_30d = [val for dt_item, val in observations if d30_cutoff <= dt_item <= anchor_dt]

        # Fallback to full series if target window is empty due to recency fallback
        if not obs_7d:
            obs_7d = [val for _, val in observations[-28:]]
        if not obs_30d:
            obs_30d = [val for _, val in observations]

        rolling_7d_mean = float(sum(obs_7d) / len(obs_7d)) if obs_7d else None
        rolling_30d_mean = float(sum(obs_30d) / len(obs_30d)) if obs_30d else None

        if allow_fallback and current_depth is not None:
            if rolling_7d_mean is None:
                rolling_7d_mean = current_depth
            if rolling_30d_mean is None:
                rolling_30d_mean = current_depth

        # Standard Deviation (min_periods=1 -> 0.0 for N < 2)
        if len(obs_30d) >= 2:
            mean_val = sum(obs_30d) / len(obs_30d)
            variance = sum((x - mean_val) ** 2 for x in obs_30d) / (len(obs_30d) - 1)
            rolling_30d_std = round(float(math.sqrt(max(0.0, variance))), 4)
        else:
            rolling_30d_std = 0.0

        features = TelemetryFeatures(
            lag_6h=round(computed_lags["lag_6h"], 4) if computed_lags["lag_6h"] is not None else None,
            lag_24h=round(computed_lags["lag_24h"], 4) if computed_lags["lag_24h"] is not None else None,
            lag_7d=round(computed_lags["lag_7d"], 4) if computed_lags["lag_7d"] is not None else None,
            lag_30d=round(computed_lags["lag_30d"], 4) if computed_lags["lag_30d"] is not None else None,
            rolling_7d_mean=round(rolling_7d_mean, 4) if rolling_7d_mean is not None else None,
            rolling_30d_mean=round(rolling_30d_mean, 4) if rolling_30d_mean is not None else None,
            rolling_30d_std=rolling_30d_std,
        )

        return features, missing_lags

    @staticmethod
    def _find_nearest_observation(
        observations: List[Tuple[datetime, float]],
        target_dt: datetime,
        tolerance: timedelta,
    ) -> Optional[float]:
        """Find the depth of the observation nearest to target_dt within tolerance."""
        best_diff: Optional[timedelta] = None
        best_val: Optional[float] = None

        for dt_item, depth_item in observations:
            diff = abs(dt_item - target_dt)
            if diff <= tolerance:
                if best_diff is None or diff < best_diff:
                    best_diff = diff
                    best_val = depth_item

        return best_val

    @staticmethod
    def _compute_summary(
        district_id: int,
        observations: List[Tuple[datetime, float]],
        current_depth: Optional[float],
    ) -> HistorySummary:
        """Compute summary statistics for the retrieved observation set."""
        if not observations:
            fallback_depth = current_depth if current_depth is not None else 0.0
            return HistorySummary(
                district_id=district_id,
                observation_count=0,
                min_depth=fallback_depth,
                max_depth=fallback_depth,
                mean_depth=fallback_depth,
            )

        depths = [depth for _, depth in observations]
        return HistorySummary(
            district_id=district_id,
            observation_count=len(depths),
            min_depth=round(float(min(depths)), 4),
            max_depth=round(float(max(depths)), 4),
            mean_depth=round(float(sum(depths) / len(depths)), 4),
        )


# Singleton instance accessor
_historical_telemetry_service_instance: Optional[HistoricalTelemetryService] = None


def get_historical_telemetry_service() -> HistoricalTelemetryService:
    """Return singleton instance of HistoricalTelemetryService."""
    global _historical_telemetry_service_instance
    if _historical_telemetry_service_instance is None:
        _historical_telemetry_service_instance = HistoricalTelemetryService()
    return _historical_telemetry_service_instance
