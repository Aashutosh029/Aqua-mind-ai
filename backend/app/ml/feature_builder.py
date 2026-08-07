"""
Production Feature Reconstruction Pipeline for AquaMind_GW_Model_v1.0.

Module: backend/app/ml/feature_builder.py
Spec:   AquaMind_Feature_Spec_v1.0 (Phase 7)

Converts validated groundwater input into the **exact** 28-feature vector
expected by the production model.  ``feature_list.json`` is the single
source of truth for feature names and ordering.

This module does **NOT** perform inference.

Design Notes
────────────
During training (Phase 7), lag / rolling / hydro features were computed
from station-level 6-hourly time series via grouped shift/rolling
operations.  At production inference time, the full time series is not
available inside the feature builder.  Instead:

*   Lag values (``lag_6h``, ``lag_24h``, ``lag_7d``, ``lag_30d``) **must**
    be supplied by the **caller** — typically from the database or sensor
    cache.  These are **required** in production (strict) mode.
*   Rolling statistics (``rolling_7d_mean``, ``rolling_30d_mean``,
    ``rolling_30d_std``) must also be supplied by the caller.
*   Hydro indicators (``monsoon_recovery_idx``, ``persistence_ratio``,
    ``drawdown_rate_30d``) are derived *inside* this builder from the
    current depth and the provided lags, exactly as Phase 7 does.

Historical Context Policy
─────────────────────────
By default (``allow_fallback_estimates=False``), the builder **raises**
``HistoricalContextUnavailableError`` when any lag or rolling value is
missing.  The model was trained on real historical telemetry — silently
substituting ``current_depth`` would violate those assumptions.

Fallback estimation (using ``current_depth`` as a proxy) is available
only when ``allow_fallback_estimates=True`` is explicitly set.  This is
**not recommended** for production and should only be used for
development, testing, or graceful-degradation scenarios where the caller
acknowledges reduced prediction reliability.

All other features (temporal, cyclical, spatial, interaction) are
reconstructed from the raw input using the exact Phase 7 formulas.
"""

from __future__ import annotations

import logging
import math
from datetime import datetime, date, timezone
from typing import Any, Dict, List, Optional, Union

import numpy as np
import pandas as pd

from app.ml.exceptions import (
    ArtifactValidationError,
    FeatureReconstructionError,
    FeatureSchemaMismatchError,
    FeatureValidationError,
    HistoricalContextUnavailableError,
    ModelNotReadyError,
)
from app.ml.groundwater_stress_loader import get_loader

logger = logging.getLogger("aquamind.ml.feature_builder")


# ─────────────────────────────────────────────────────────────────────────────
# IMD Season Mapping (identical to Phase 5 timestamp_processor.py)
# ─────────────────────────────────────────────────────────────────────────────
_SEASON_BY_MONTH: Dict[int, str] = {
    1: "Winter", 2: "Winter", 3: "Pre-Monsoon",
    4: "Pre-Monsoon", 5: "Pre-Monsoon", 6: "Monsoon",
    7: "Monsoon", 8: "Monsoon", 9: "Monsoon",
    10: "Post-Monsoon", 11: "Post-Monsoon", 12: "Winter",
}

_SEASON_ORDINAL_MAP: Dict[str, int] = {
    "Pre-Monsoon": 1,
    "Monsoon": 2,
    "Post-Monsoon": 3,
    "Winter": 4,
}

# ─────────────────────────────────────────────────────────────────────────────
# Regional Hydrogeological Zone mapping (identical to Phase 7 spatial_features.py)
# ─────────────────────────────────────────────────────────────────────────────
_EASTERN_ALLUVIAL = frozenset({
    "ALWAR", "BHARATPUR", "DHOLPUR", "KOTA", "BARAN",
    "KARAULI", "SAWAI MADHOPUR", "BUNDI",
})
_SOUTHERN_HARDROCK = frozenset({
    "UDAIPUR", "BANSWARA", "DUNGARPUR", "CHITTORGARH",
    "PRATAPGARH", "RAJSAMAND", "BHILWARA",
})
_WESTERN_ARID = frozenset({
    "JAISALMER", "BIKANER", "BARMER", "JALORE", "CHURU",
})


def _assign_hydro_zone(district: str) -> int:
    """Map a district name to its hydrogeological zone (1–4).

    Zones (Phase 7 spatial_features.py):
        1: Eastern Alluvial
        2: Southern Hard-Rock
        3: Central Semi-Arid (default)
        4: Western Arid
    """
    d = district.upper().strip()
    if d in _EASTERN_ALLUVIAL:
        return 1
    if d in _SOUTHERN_HARDROCK:
        return 2
    if d in _WESTERN_ARID:
        return 4
    return 3  # Central Semi-Arid default


# ─────────────────────────────────────────────────────────────────────────────
# Datetime parser (mirrors Phase 5 / existing backend conventions)
# ─────────────────────────────────────────────────────────────────────────────

_DATE_FORMATS = (
    "%d-%m-%Y %H:%M",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
    "%d/%m/%Y %H:%M",
    "%d-%m-%Y",
)


def _parse_datetime(
    value: Optional[Union[str, datetime, date]],
) -> datetime:
    """Parse a raw datetime value into a ``datetime`` object.

    Falls back to the current UTC time if parsing fails.
    """
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time().replace(hour=8))
    if value:
        for fmt in _DATE_FORMATS:
            try:
                return datetime.strptime(str(value).strip(), fmt)
            except ValueError:
                continue
        try:
            return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            logger.warning("Could not parse datetime '%s'. Falling back to current UTC.", value)
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ─────────────────────────────────────────────────────────────────────────────
# Production Feature Builder
# ─────────────────────────────────────────────────────────────────────────────


# Historical feature fields that MUST be supplied from telemetry
_HISTORICAL_LAG_FIELDS = ("lag_6h", "lag_24h", "lag_7d", "lag_30d")
_HISTORICAL_ROLLING_FIELDS = ("rolling_7d_mean", "rolling_30d_mean", "rolling_30d_std")
_ALL_HISTORICAL_FIELDS = _HISTORICAL_LAG_FIELDS + _HISTORICAL_ROLLING_FIELDS


class GroundwaterFeatureBuilder:
    """Build a single prediction-ready feature vector for AquaMind_GW_Model_v1.0.

    Usage (production — strict mode, default)
    ──────────────────────────────────────────
    >>> builder = GroundwaterFeatureBuilder()
    >>> df = builder.build(input_data)  # raises if historical context missing

    Usage (development / testing — fallback mode)
    ──────────────────────────────────────────────
    >>> builder = GroundwaterFeatureBuilder(allow_fallback_estimates=True)
    >>> df = builder.build(input_data)  # uses current_depth as proxy

    Parameters
    ----------
    allow_fallback_estimates : bool, default False
        When ``False`` (production default), missing lag / rolling values
        cause ``HistoricalContextUnavailableError``.  When ``True``,
        ``current_depth`` is used as a fallback proxy — this mode should
        only be used for development, testing, or explicit graceful
        degradation.

    The loader must be loaded before using this class
    (``get_loader().load()``).
    """

    def __init__(self, *, allow_fallback_estimates: bool = False) -> None:
        loader = get_loader()
        if not loader.is_ready:
            raise ModelNotReadyError(
                "GroundwaterFeatureBuilder requires the production model loader "
                "to be loaded first."
            )
        self._feature_list: List[str] = loader.feature_list
        self._allow_fallback: bool = allow_fallback_estimates

        if self._allow_fallback:
            logger.warning(
                "GroundwaterFeatureBuilder initialised with "
                "allow_fallback_estimates=True — fallback estimation is "
                "enabled. This is NOT recommended for production."
            )

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def build(self, input_data: Dict[str, Any]) -> pd.DataFrame:
        """Reconstruct the production feature vector from validated input.

        Parameters
        ----------
        input_data : dict
            Raw input containing at minimum:
                - ``latitude`` (float)
                - ``longitude`` (float)
                - ``rl_msl`` (float) — Reduced Level above Mean Sea Level
                - ``district`` (str) — Rajasthan district name
                - ``datetime`` or ``data_acquisition_time`` (str/datetime)
                - ``current_depth`` (float) — current groundwater depth

            Historical telemetry (required in strict mode):
                - ``lag_6h`` (float)
                - ``lag_24h`` (float)
                - ``lag_7d`` (float)
                - ``lag_30d`` (float)
                - ``rolling_7d_mean`` (float)
                - ``rolling_30d_mean`` (float)
                - ``rolling_30d_std`` (float)

            In strict mode (default), all historical fields above are
            **required**.  If any are missing,
            ``HistoricalContextUnavailableError`` is raised.

            In fallback mode (``allow_fallback_estimates=True``),
            missing lag/rolling values are estimated from
            ``current_depth``.  This is **not recommended** for
            production.

        Returns
        -------
        pd.DataFrame
            A single-row DataFrame with exactly the 28 production features
            in the order defined by ``feature_list.json``.

        Raises
        ------
        FeatureReconstructionError
            If a required input field is missing or invalid.
        HistoricalContextUnavailableError
            If historical telemetry is missing and fallback is disabled.
        FeatureValidationError
            If the reconstructed vector fails numeric validation.
        FeatureSchemaMismatchError
            If the final column order does not match ``feature_list.json``.
        """
        logger.info("Feature reconstruction started.")

        # ── 1. Parse & validate raw inputs ────────────────────────────
        parsed = self._parse_input(input_data)

        # ── 2. Reconstruct all 28 features ────────────────────────────
        features = self._reconstruct_features(parsed)

        # ── 3. Assemble single-row DataFrame in official order ────────
        df = self._assemble_dataframe(features)

        # ── 4. Validate the vector ────────────────────────────────────
        self._validate_vector(df)

        # ── 5. Schema alignment (uses loader.validate_feature_order) ──
        loader = get_loader()
        loader.validate_feature_order(list(df.columns))

        logger.info(
            "Feature reconstruction completed — %d features, schema validated.",
            len(df.columns),
        )
        return df

    # ------------------------------------------------------------------
    # Private: input parsing
    # ------------------------------------------------------------------

    def _parse_input(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract and validate required fields from raw input."""
        errors: List[str] = []

        # --- Required physical fields ---
        latitude = data.get("latitude")
        longitude = data.get("longitude")
        rl_msl = data.get("rl_msl")

        if latitude is None:
            errors.append("Missing required field: 'latitude'.")
        if longitude is None:
            errors.append("Missing required field: 'longitude'.")
        if rl_msl is None:
            errors.append("Missing required field: 'rl_msl'.")

        if errors:
            raise FeatureReconstructionError(" | ".join(errors))

        # --- Datetime ---
        dt_raw = (
            data.get("datetime")
            or data.get("data_acquisition_time")
            or data.get("observation_date")
        )
        dt = _parse_datetime(dt_raw)

        # --- District (for hydro zone) ---
        district = str(data.get("district", "Nagaur")).strip().title()

        # --- Current depth (required for hydro indicators) ---
        current_depth_raw = data.get("current_depth")
        if current_depth_raw is None:
            errors.append("Missing required field: 'current_depth'.")
            current_depth_val = 0.0
        else:
            current_depth_val = float(current_depth_raw)

        if errors:
            raise FeatureReconstructionError(" | ".join(errors))

        # --- Historical telemetry (lag & rolling) ---
        # Identify which historical fields are missing from the input
        missing_historical: List[str] = [
            field for field in _ALL_HISTORICAL_FIELDS
            if data.get(field) is None
        ]

        if missing_historical and not self._allow_fallback:
            # STRICT MODE (production default): refuse to proceed
            logger.error(
                "Historical context unavailable — missing: %s. "
                "Fallback estimation is disabled.",
                missing_historical,
            )
            raise HistoricalContextUnavailableError(missing_historical)

        if missing_historical and self._allow_fallback:
            logger.warning(
                "Fallback estimation enabled — substituting current_depth "
                "(%.2f) for %d missing historical field(s): %s. "
                "Prediction reliability may be reduced.",
                current_depth_val,
                len(missing_historical),
                missing_historical,
            )

        # ── Normalize telemetry depth values to negative research convention ──
        # API clients send positive depth below ground level (+15m, +35m, +65m).
        # The ML model was trained on negative water level values (-15m, -35m, -65m).
        current_depth = _normalize_depth_convention(current_depth_val)

        # Resolve values: use provided data or fallback if allowed, normalized to negative convention
        lag_6h = _normalize_depth_convention(_to_float(data.get("lag_6h"), current_depth_val))
        lag_24h = _normalize_depth_convention(_to_float(data.get("lag_24h"), current_depth_val))
        lag_7d = _normalize_depth_convention(_to_float(data.get("lag_7d"), current_depth_val))
        lag_30d = _normalize_depth_convention(_to_float(data.get("lag_30d"), current_depth_val))

        rolling_7d_mean = _normalize_depth_convention(_to_float(data.get("rolling_7d_mean"), current_depth_val))
        rolling_30d_mean = _normalize_depth_convention(_to_float(data.get("rolling_30d_mean"), current_depth_val))
        rolling_30d_std = _to_float(data.get("rolling_30d_std"), 0.0)  # UNCHANGED (standard deviation is non-negative)

        return {
            "latitude": float(latitude),
            "longitude": float(longitude),
            "rl_msl": float(rl_msl),
            "dt": dt,
            "district": district,
            "current_depth": current_depth,
            "lag_6h": lag_6h,
            "lag_24h": lag_24h,
            "lag_7d": lag_7d,
            "lag_30d": lag_30d,
            "rolling_7d_mean": rolling_7d_mean,
            "rolling_30d_mean": rolling_30d_mean,
            "rolling_30d_std": rolling_30d_std,
        }

    # ------------------------------------------------------------------
    # Private: feature reconstruction (Phase 7 formulas)
    # ------------------------------------------------------------------

    def _reconstruct_features(self, p: Dict[str, Any]) -> Dict[str, float]:
        """Reconstruct all 28 production features using exact Phase 7 formulas."""
        dt: datetime = p["dt"]
        month = dt.month
        hour = dt.hour

        # ── Core Physical Features ────────────────────────────────────
        latitude = p["latitude"]
        longitude = p["longitude"]
        rl_msl = p["rl_msl"]

        # ── Temporal Features (Phase 5: timestamp_processor.py) ───────
        year = float(dt.year)
        month_f = float(month)
        quarter = float(dt.month // 3 + 1) if dt.month % 3 != 0 else float(dt.month // 3)
        # pd.Timestamp quarter formula equivalent
        quarter = float((dt.month - 1) // 3 + 1)
        week = float(dt.isocalendar().week)
        day_of_week = float(dt.weekday())  # Monday=0 … Sunday=6
        hour_f = float(hour)

        # 6-hourly grid snap (Phase 5): grid_hour = (hour // 6) * 6
        grid_hour = float((hour // 6) * 6)

        # Season (IMD mapping from Phase 5)
        season_name = _SEASON_BY_MONTH.get(month, "Winter")

        # Season ordinal (Phase 7 temporal_features.py)
        season_ordinal = float(_SEASON_ORDINAL_MAP.get(season_name, 1))

        # ── Cyclical Features (Phase 7 temporal_features.py) ──────────
        # month_sin = sin(2π * month / 12)
        month_sin = math.sin(2.0 * math.pi * month / 12.0)
        # month_cos = cos(2π * month / 12)
        month_cos = math.cos(2.0 * math.pi * month / 12.0)
        # hour_sin = sin(2π * hour / 24)
        hour_sin = math.sin(2.0 * math.pi * hour / 24.0)
        # hour_cos = cos(2π * hour / 24)
        hour_cos = math.cos(2.0 * math.pi * hour / 24.0)

        # ── Spatial / Hydro Zone (Phase 7 spatial_features.py) ────────
        hydro_zone = float(_assign_hydro_zone(p["district"]))

        # ── Lag Features (provided by caller / defaults) ──────────────
        lag_6h = p["lag_6h"]
        lag_24h = p["lag_24h"]
        lag_7d = p["lag_7d"]
        lag_30d = p["lag_30d"]

        # ── Rolling Features (provided by caller / defaults) ──────────
        rolling_7d_mean = p["rolling_7d_mean"]
        rolling_30d_mean = p["rolling_30d_mean"]
        rolling_30d_std = p["rolling_30d_std"]

        # ── Hydrogeological Indicators (Phase 7 hydro_features.py) ────
        current_depth = p["current_depth"]
        # monsoon_recovery_idx = Depth_t - lag_30d
        monsoon_recovery_idx = current_depth - lag_30d
        # persistence_ratio = Depth_t / (lag_24h + 1e-5)
        persistence_ratio = current_depth / (lag_24h + 1e-5)
        # drawdown_rate_30d = (Depth_t - lag_30d) / 30.0
        drawdown_rate_30d = (current_depth - lag_30d) / 30.0

        # ── Interaction Features (Phase 7 interaction_features.py) ────
        # lat_lon_prod = Latitude * Longitude
        lat_lon_prod = latitude * longitude
        # season_zone_mult = season_ordinal * hydro_zone
        season_zone_mult = season_ordinal * hydro_zone

        return {
            "Latitude": latitude,
            "Longitude": longitude,
            "RL_MSL": rl_msl,
            "year": year,
            "month": month_f,
            "quarter": quarter,
            "week": week,
            "day_of_week": day_of_week,
            "hour": hour_f,
            "grid_hour": grid_hour,
            "season_ordinal": season_ordinal,
            "month_sin": month_sin,
            "month_cos": month_cos,
            "hour_sin": hour_sin,
            "hour_cos": hour_cos,
            "hydro_zone": hydro_zone,
            "lag_6h": lag_6h,
            "lag_24h": lag_24h,
            "lag_7d": lag_7d,
            "lag_30d": lag_30d,
            "rolling_7d_mean": rolling_7d_mean,
            "rolling_30d_mean": rolling_30d_mean,
            "rolling_30d_std": rolling_30d_std,
            "monsoon_recovery_idx": monsoon_recovery_idx,
            "persistence_ratio": persistence_ratio,
            "drawdown_rate_30d": drawdown_rate_30d,
            "lat_lon_prod": lat_lon_prod,
            "season_zone_mult": season_zone_mult,
        }

    # ------------------------------------------------------------------
    # Private: DataFrame assembly
    # ------------------------------------------------------------------

    def _assemble_dataframe(self, features: Dict[str, float]) -> pd.DataFrame:
        """Assemble features into a single-row DataFrame in official order.

        Column order is dictated exclusively by ``feature_list.json``.
        """
        missing = [f for f in self._feature_list if f not in features]
        unexpected = [f for f in features if f not in self._feature_list]

        if missing:
            raise FeatureReconstructionError(
                f"Cannot assemble feature vector — missing features: {missing}"
            )
        if unexpected:
            logger.warning(
                "Dropping %d unexpected feature(s) not in feature_list.json: %s",
                len(unexpected),
                unexpected,
            )

        # Build row in exact feature_list.json order — no manual guessing
        row = {name: features[name] for name in self._feature_list}
        return pd.DataFrame([row], columns=self._feature_list)

    # ------------------------------------------------------------------
    # Private: numeric validation  (Task 4)
    # ------------------------------------------------------------------

    def _validate_vector(self, df: pd.DataFrame) -> None:
        """Validate the reconstructed feature vector for numeric integrity."""
        issues: List[str] = []

        # --- Missing features ---
        expected = set(self._feature_list)
        actual = set(df.columns)
        missing = expected - actual
        if missing:
            issues.append(f"Missing features: {sorted(missing)}")

        # --- Duplicate features ---
        dupes = df.columns[df.columns.duplicated()].tolist()
        if dupes:
            issues.append(f"Duplicate features: {dupes}")

        # --- Unexpected features ---
        extra = actual - expected
        if extra:
            issues.append(f"Unexpected features: {sorted(extra)}")

        # --- Feature order ---
        if list(df.columns) != self._feature_list:
            issues.append(
                "Feature order does not match feature_list.json."
            )

        # --- NaN values ---
        nan_cols = df.columns[df.isnull().any()].tolist()
        if nan_cols:
            issues.append(f"NaN values in: {nan_cols}")

        # --- Infinite values ---
        num_cols = df.select_dtypes(include=[np.number]).columns
        inf_cols = [c for c in num_cols if np.isinf(df[c]).any()]
        if inf_cols:
            issues.append(f"Infinite values in: {inf_cols}")

        # --- Non-numeric columns ---
        non_numeric = [
            c for c in df.columns
            if not pd.api.types.is_numeric_dtype(df[c])
        ]
        if non_numeric:
            issues.append(f"Non-numeric columns: {non_numeric}")

        if issues:
            logger.error("Feature validation failed: %s", issues)
            raise FeatureValidationError(issues)

        logger.debug("Feature vector validation passed.")


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────


def _normalize_depth_convention(value: float) -> float:
    """Normalize positive depth below ground level (m bgl) to negative groundwater level.

    The ML model was trained on negative water level telemetry values (-7m, -20m, -45m).
    Public API callers provide positive depth below ground level (3m, 15m, 35m, 65m).
    This function converts positive depth to negative groundwater level convention exactly once.

    Example:
        15.0 -> -15.0
        35.0 -> -35.0
        -35.0 -> -35.0 (preserves already negative values, avoiding double-negation)
    """
    if value == 0.0:
        return 0.0
    return -abs(value)


def _to_float(value: Any, default: float) -> float:
    """Coerce a value to float, returning *default* when None or invalid."""
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default
