"""
Region Configuration Module for AquaMind AI.

Defines declarative region crop eligibility mapping to support Rajasthan MVP
and seamless future expansion to all Indian states without retraining ML models.
"""

from typing import Dict, Set, Optional

# Master List of all 22 ML-supported crop classes
ALL_ML_CROPS: Set[str] = {
    "apple", "banana", "blackgram", "chickpea", "coconut", "coffee", "cotton",
    "grapes", "jute", "kidneybeans", "lentil", "maize", "mango", "mothbeans",
    "mungbean", "muskmelon", "orange", "papaya", "pigeonpeas", "pomegranate",
    "rice", "watermelon"
}

# Regional Eligible Crops Map
REGION_CROP_ELIGIBILITY: Dict[str, Set[str]] = {
    "ALL": ALL_ML_CROPS,  # Developer / Testing mode - all 22 crops eligible
    "RAJASTHAN": {
        "blackgram", "chickpea", "cotton", "grapes", "kidneybeans", "lentil", "maize", "mango",
        "mothbeans", "mungbean", "muskmelon", "orange", "papaya", "pigeonpeas", "pomegranate",
        "rice", "watermelon"
    },
    "KARNATAKA": {
        "coffee", "cotton", "rice", "maize", "coconut", "banana", "mango",
        "pomegranate", "pigeonpeas", "blackgram", "chickpea"
    },
    "MAHARASHTRA": {
        "cotton", "pomegranate", "grapes", "orange", "maize", "pigeonpeas",
        "chickpea", "rice", "banana", "mango"
    },
    "PUNJAB": {
        "wheat", "rice", "cotton", "maize", "mustard", "chickpea"
    }
}


def get_eligible_crops_for_region(region_name: Optional[str]) -> Set[str]:
    """
    Returns the set of eligible crop names for the specified region.
    If region_name is None, empty, or 'ALL', returns all 22 ML crops.
    """
    if not region_name:
        return ALL_ML_CROPS
    clean_name = str(region_name).strip().upper()
    return REGION_CROP_ELIGIBILITY.get(clean_name, ALL_ML_CROPS)
