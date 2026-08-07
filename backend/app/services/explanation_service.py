"""
Explainable AI (XAI) Service Module.

Module: backend/app/services/explanation_service.py

Provides pure Python explanation generation for groundwater stress predictions.
Extracts native Random Forest feature importances, pairs them with current inference
feature values, maps technical feature names to human-readable descriptions,
and generates qualitative confidence ratings and deterministic executive summaries.

Zero external dependencies (No SHAP, LIME, FastAPI, or DB).
"""

import logging
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd

from app.schemas.groundwater_explanation import (
    FeatureImportanceSchema,
    GroundwaterExplanationSchema,
)

logger = logging.getLogger("aquamind.services.explanation_service")

# Centralized human-readable feature display names mapping
FEATURE_DISPLAY_NAMES: Dict[str, str] = {
    "lag_6h": "Historical observation depth (6h lag)",
    "lag_24h": "Historical observation depth (24h lag)",
    "lag_7d": "Historical observation depth (7d lag)",
    "lag_30d": "Historical observation depth (30d lag)",
    "rolling_7d_mean": "7-day historical moving average",
    "rolling_30d_mean": "30-day historical moving average",
    "rolling_30d_std": "30-day historical depth variability",
    "drawdown_rate_30d": "Monthly groundwater decline rate",
    "monsoon_recovery_idx": "Seasonal monsoon groundwater recovery index",
    "hydro_zone": "Regional hydrogeological zone",
    "season_ordinal": "Current seasonal period",
    "latitude": "Latitude coordinate",
    "longitude": "Longitude coordinate",
    "rl_msl": "Reduced Level above Mean Sea Level",
    "current_depth": "Input groundwater depth",
}


class ExplanationService:
    """Service for generating Explainable AI (XAI) prediction explanations."""

    def get_qualitative_confidence(self, confidence: float) -> str:
        """Categorize quantitative prediction confidence score into qualitative tiers.

        Rules:
        - >= 0.95 -> Very High
        - 0.90 to 0.95 -> High
        - 0.75 to 0.90 -> Moderate
        - < 0.75 -> Low
        """
        conf_val = float(confidence)
        if conf_val >= 0.95:
            return "Very High"
        elif conf_val >= 0.90:
            return "High"
        elif conf_val >= 0.75:
            return "Moderate"
        else:
            return "Low"

    def get_feature_display_name(self, feature_name: str) -> str:
        """Return human-readable display name for a technical feature key."""
        norm_key = str(feature_name).strip().lower()
        if norm_key in FEATURE_DISPLAY_NAMES:
            return FEATURE_DISPLAY_NAMES[norm_key]
        for key, display in FEATURE_DISPLAY_NAMES.items():
            if key.lower() == norm_key:
                return display
        # Fallback readable transformation
        return norm_key.replace("_", " ").title()

    def generate_explanation_summary(self, predicted_label: str, confidence_level: str) -> str:
        """Generate a deterministic executive explanation summary string based on prediction label and confidence tier."""
        label_str = str(predicted_label).strip()

        if label_str in ("Critical", "Over-Exploited"):
            reason = "recent groundwater measurements and monthly groundwater trends indicate persistent depletion"
        elif label_str == "Semi-Critical":
            reason = "water table measurements indicate moderate drawdown and seasonal variability"
        else:
            reason = "recent groundwater measurements and monthly groundwater trends indicate stable conditions"

        return (
            f"Groundwater stress was classified as {label_str} because {reason}. "
            f"The prediction confidence is {confidence_level}."
        )

    def explain_prediction(
        self,
        model: Any,
        feature_dataframe: Any,
        predicted_label: str,
        confidence: float,
        top_k: int = 5
    ) -> GroundwaterExplanationSchema:
        """Extract feature importances, current values, qualitative confidence, and summary.

        Parameters
        ----------
        model : Any
            Trained Random Forest model object possessing feature_importances_ and feature_names_in_.
        feature_dataframe : Any
            pandas DataFrame or numpy array containing current inference feature values.
        predicted_label : str
            Stress classification label (Safe, Semi-Critical, Critical, Over-Exploited).
        confidence : float
            Numeric model prediction confidence score (0.0 to 1.0).
        top_k : int, default 5
            Number of top contributing features to include in explanation payload.

        Returns
        -------
        GroundwaterExplanationSchema
            Structured XAI explanation payload.
        """
        confidence_level = self.get_qualitative_confidence(confidence)

        # 1. Retrieve feature importances from trained Random Forest model
        if hasattr(model, "feature_importances_"):
            importances = np.array(model.feature_importances_, dtype=float)
        else:
            logger.warning("[XAI] Model has no feature_importances_ attribute; using equal weighting fallback.")
            n_cols = len(feature_dataframe.columns) if hasattr(feature_dataframe, "columns") else 1
            importances = np.ones(n_cols) / max(1, n_cols)

        # Normalize importances so sum is 100.0%
        total_imp = float(np.sum(importances))
        if total_imp > 0:
            norm_importances = (importances / total_imp) * 100.0
        else:
            norm_importances = importances

        # 2. Retrieve feature names
        if hasattr(model, "feature_names_in_"):
            feature_names = [str(f) for f in model.feature_names_in_]
        elif hasattr(feature_dataframe, "columns"):
            feature_names = [str(c) for c in feature_dataframe.columns]
        else:
            feature_names = [f"feature_{i}" for i in range(len(importances))]

        # 3. Retrieve current feature values from input dataframe / array
        feature_values: Dict[str, float] = {}
        if isinstance(feature_dataframe, pd.DataFrame) and not feature_dataframe.empty:
            row = feature_dataframe.iloc[0]
            for col in row.index:
                try:
                    feature_values[str(col)] = float(row[col])
                except (ValueError, TypeError):
                    feature_values[str(col)] = 0.0
        elif isinstance(feature_dataframe, (np.ndarray, list)):
            arr = np.array(feature_dataframe).flatten()
            for idx, name in enumerate(feature_names):
                if idx < len(arr):
                    try:
                        feature_values[name] = float(arr[idx])
                    except (ValueError, TypeError):
                        feature_values[name] = 0.0

        # 4. Pair and sort features by importance descending
        paired = []
        for idx, name in enumerate(feature_names):
            imp_pct = float(norm_importances[idx]) if idx < len(norm_importances) else 0.0
            val = feature_values.get(name, 0.0)
            display = self.get_feature_display_name(name)
            paired.append({
                "feature": name,
                "display_name": display,
                "value": round(val, 4),
                "importance": round(imp_pct, 2)
            })

        # Rank descending by importance
        paired.sort(key=lambda x: x["importance"], reverse=True)

        # Select top K
        top_k_features = [
            FeatureImportanceSchema(
                feature=item["feature"],
                display_name=item["display_name"],
                value=item["value"],
                importance=item["importance"]
            )
            for item in paired[:top_k]
        ]

        # 5. Generate executive explanation summary
        summary = self.generate_explanation_summary(predicted_label, confidence_level)

        return GroundwaterExplanationSchema(
            confidence_score=round(float(confidence), 4),
            confidence_level=confidence_level,
            top_features=top_k_features,
            explanation_summary=summary
        )


# Global singleton instance
explanation_service = ExplanationService()
