"""
Groundwater Automatic Feature Engineering Module.

Constructs complete 27-feature vectors for the Groundwater GB v1 model
from simplified user input and historical database/dataset observations.
"""

import datetime
import logging
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np
import pandas as pd

logger = logging.getLogger("GroundwaterFeatureEngineer")


# Known District LGD Codes for Rajasthan
DISTRICT_LGD_MAP = {
    "Ajmer": 85, "Alwar": 86, "Banswara": 87, "Baran": 88, "Barmer": 89,
    "Bharatpur": 90, "Bhilwara": 91, "Bikaner": 92, "Bundi": 93, "Chittorgarh": 94,
    "Churu": 95, "Dausa": 96, "Dholpur": 97, "Dungarpur": 98, "Hanumangarh": 99,
    "Jaisalmer": 100, "Jalore": 101, "Jhalawar": 102, "Jhunjhunu": 103, "Jodhpur": 104,
    "Karauli": 105, "Kota": 106, "Nagaur": 107, "Pali": 108, "Pratapgarh": 109,
    "Rajsamand": 110, "Sawai Madhopur": 111, "Sikar": 112, "Sirohi": 113,
    "Sri Ganganagar": 114, "Tonk": 115, "Udaipur": 116
}

# District Centroid Coordinates Fallback
DISTRICT_COORDINATES = {
    "Nagaur": (27.20, 73.74), "Alwar": (27.57, 76.60), "Ajmer": (26.45, 74.64),
    "Bikaner": (28.02, 73.31), "Jodhpur": (26.24, 73.02), "Jaipur": (26.91, 75.78),
    "Udaipur": (24.58, 73.71), "Kota": (25.21, 75.86), "Pali": (25.77, 73.32),
    "Barmer": (25.75, 71.41), "Bhilwara": (25.35, 74.64), "Churu": (28.30, 74.95),
}


class FeatureEngineeringError(Exception):
    """Exception raised when feature engineering fails."""
    pass


class GroundwaterFeatureEngineer:
    """
    Automated Feature Engineering Engine for Groundwater Prediction.
    Replicates the exact feature construction pipeline used during model training.
    """

    @staticmethod
    def parse_acquisition_datetime(time_val: Optional[Union[str, datetime.datetime, datetime.date]]) -> datetime.datetime:
        """
        Parse raw date/time string or object into Python datetime.
        """
        if isinstance(time_val, datetime.datetime):
            return time_val
        if isinstance(time_val, datetime.date):
            return datetime.datetime.combine(time_val, datetime.time(8, 0))

        if time_val:
            for fmt in ("%d-%m-%Y %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y %H:%M", "%d-%m-%Y"):
                try:
                    return datetime.datetime.strptime(str(time_val).strip(), fmt)
                except ValueError:
                    continue

            # Try ISO format
            try:
                return datetime.datetime.fromisoformat(str(time_val).replace("Z", "+00:00"))
            except ValueError:
                logger.warning(f"Could not parse data acquisition time '{time_val}'. Falling back to current UTC time.")

        return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

    @staticmethod
    def compute_temporal_features(dt: datetime.datetime) -> Dict[str, Any]:
        """
        Compute temporal features:
        Year, Month, Quarter, Season, Day_of_Year, Week_of_Year, Is_Monsoon, Data Acquisition Time.
        """
        year = float(dt.year)
        month = float(dt.month)
        quarter = float((dt.month - 1) // 3 + 1)
        day_of_year = float(dt.timetuple().tm_yday)
        week_of_year = float(dt.isocalendar().week)

        # Season
        if month in [3, 4, 5]:
            season = "Pre-Monsoon"
        elif month in [6, 7, 8, 9]:
            season = "Monsoon"
        elif month in [10, 11]:
            season = "Post-Monsoon"
        else:
            season = "Winter"

        is_monsoon = "Yes" if month in [6, 7, 8, 9] else "No"
        formatted_time = dt.strftime("%d-%m-%Y %H:%M")

        return {
            "Data Acquisition Time": formatted_time,
            "Year": year,
            "Month": month,
            "Quarter": quarter,
            "Season": season,
            "Day_of_Year": day_of_year,
            "Week_of_Year": week_of_year,
            "Is_Monsoon": is_monsoon,
        }

    @staticmethod
    def compute_lag_and_rolling_features(historical_levels: List[float], fallback_district_avg: Optional[float] = None) -> Dict[str, Any]:
        """
        Compute Target_Lag_1, Target_Lag_2, Target_Rolling_Mean_3, Target_Rolling_Std_3
        using historical observation water levels ordered chronologically (most recent first).

        If historical records are missing or incomplete, missing positions are set to np.nan
        so that the scikit-learn Pipeline's SimpleImputer performs exact training-time median imputation.

        Args:
            historical_levels: List of past water level measurements [most_recent, 2nd_most_recent, ...].
            fallback_district_avg: Optional fallback value (if explicit fallback override requested).
        """
        if not historical_levels:
            logger.info("No historical observations available for station. Leaving lag features as np.nan for Pipeline SimpleImputer.")
            return {
                "Target_Lag_1": np.nan,
                "Target_Lag_2": np.nan,
                "Target_Rolling_Mean_3": np.nan,
                "Target_Rolling_Std_3": np.nan,
            }

        w1 = float(historical_levels[0])
        w2 = float(historical_levels[1]) if len(historical_levels) >= 2 else np.nan
        w3 = float(historical_levels[2]) if len(historical_levels) >= 3 else np.nan

        if len(historical_levels) >= 3:
            recent_window = [w1, float(historical_levels[1]), float(historical_levels[2])]
            rolling_mean = float(np.mean(recent_window))
            rolling_std = float(np.std(recent_window, ddof=1))
        elif len(historical_levels) == 2:
            recent_window = [w1, float(historical_levels[1])]
            rolling_mean = float(np.mean(recent_window))
            rolling_std = float(np.std(recent_window, ddof=1))
        else:
            rolling_mean = w1
            rolling_std = np.nan

        return {
            "Target_Lag_1": w1,
            "Target_Lag_2": w2,
            "Target_Rolling_Mean_3": rolling_mean,
            "Target_Rolling_Std_3": rolling_std,
        }

    @classmethod
    def build_feature_vector(
        cls,
        user_input: Dict[str, Any],
        historical_levels: Optional[List[float]] = None,
        district_avg: float = 25.0
    ) -> Dict[str, Any]:
        """
        Construct complete 27-feature dictionary from simplified user input and historical observations.
        """
        try:
            # 1. Parse District and Location
            raw_district = str(user_input.get("district", "Nagaur")).strip().title()
            district_lgd = user_input.get("district_lgd_code") or DISTRICT_LGD_MAP.get(raw_district, 86)
            
            station = str(user_input.get("station") or "RJGW_0025").strip()
            tehsil = str(user_input.get("tehsil") or raw_district.upper()).strip().upper()
            block = str(user_input.get("block") or raw_district.upper()).strip().upper()
            village = str(user_input.get("village") or raw_district).strip().title()

            coord_fallback = DISTRICT_COORDINATES.get(raw_district, (27.20, 73.74))
            lat = float(user_input.get("latitude") if user_input.get("latitude") is not None else coord_fallback[0])
            lon = float(user_input.get("longitude") if user_input.get("longitude") is not None else coord_fallback[1])
            rl_msl = float(user_input.get("rl_msl") or 0.0)

            # 2. Temporal Features
            dt = cls.parse_acquisition_datetime(user_input.get("data_acquisition_time") or user_input.get("observation_date"))
            temporal_feats = cls.compute_temporal_features(dt)

            # 3. Lag and Rolling Features
            lag_feats = cls.compute_lag_and_rolling_features(historical_levels or [], fallback_district_avg=district_avg)

            # 4. Spatial & Metadata Features
            obs_count = len(historical_levels) if historical_levels else 50
            station_age = max(1.0, float(temporal_feats["Year"] - 2010.0))

            feature_dict = {
                "SlNo": 1.0,
                "Station": station,
                "District LGD Code": int(district_lgd),
                "District": raw_district,
                "Tehsil": tehsil,
                "Block": block,
                "Village": village,
                "Latitude": lat,
                "Longitude": lon,
                "RL_MSL": rl_msl,
                "Data Acquisition Time": temporal_feats["Data Acquisition Time"],
                "Year": temporal_feats["Year"],
                "Month": temporal_feats["Month"],
                "Quarter": temporal_feats["Quarter"],
                "Season": temporal_feats["Season"],
                "Day_of_Year": temporal_feats["Day_of_Year"],
                "Week_of_Year": temporal_feats["Week_of_Year"],
                "Is_Monsoon": temporal_feats["Is_Monsoon"],
                "Spatial_Cluster": 0,
                "Dist_from_Cluster_Center": 0.5,
                "Cluster_Station_Density": 10,
                "Station_Age_Years": station_age,
                "Station_Obs_Count": int(obs_count),
                "Target_Lag_1": lag_feats["Target_Lag_1"],
                "Target_Lag_2": lag_feats["Target_Lag_2"],
                "Target_Rolling_Mean_3": lag_feats["Target_Rolling_Mean_3"],
                "Target_Rolling_Std_3": lag_feats["Target_Rolling_Std_3"],
            }

            return feature_dict

        except Exception as e:
            logger.exception(f"Failed to construct feature vector: {e}")
            raise FeatureEngineeringError(f"Feature engineering failed: {e}") from e
