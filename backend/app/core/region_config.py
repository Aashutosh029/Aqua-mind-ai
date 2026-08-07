"""
Region Configuration Module for AquaMind AI.

Defines declarative region crop eligibility mapping to support Rajasthan Agricultural
Decision Support System and seamless expansion without retraining ML models.
"""

from typing import Dict, Set, Optional

# Master List of all ML-supported crop classes in the trained model
ALL_ML_CROPS: Set[str] = {
    "apple", "banana", "blackgram", "chickpea", "coconut", "coffee", "cotton",
    "grapes", "jute", "kidneybeans", "lentil", "maize", "mango", "mothbeans",
    "mungbean", "muskmelon", "orange", "papaya", "pigeonpeas", "pomegranate",
    "rice", "watermelon"
}

# Non-Rajasthan / High-Rainfall Tropical / Alpine crops strictly excluded from Rajasthan agriculture
STRICT_NON_RAJASTHAN_CROPS: Set[str] = {
    "coffee", "apple", "banana", "jute", "coconut", "tea", "rubber", "cocoa", "arecanut", "oil palm", "cherry"
}

# Western Arid & Semi-Arid Rajasthan Districts (Barmer, Jaisalmer, Bikaner, Jodhpur, Nagaur, Churu, Jalore, Sikar, Jhunjhunu, Pali, Sirohi)
WESTERN_ARID_DISTRICTS: Set[str] = {
    "barmer", "jaisalmer", "bikaner", "jodhpur", "nagaur", "churu", 
    "jalore", "sikar", "jhunjhunu", "pali", "sirohi"
}

# Drought-Tolerant & Low-Water Crops for Western Rajasthan
WESTERN_RAJASTHAN_CROPS: Set[str] = {
    "mothbeans", "mungbean", "chickpea", "lentil", "maize", 
    "muskmelon", "watermelon", "pomegranate", "pigeonpeas", "blackgram", "kidneybeans"
}

# Eastern & South-Eastern Sub-Humid Fertile Rajasthan Crops
EASTERN_RAJASTHAN_CROPS: Set[str] = {
    "blackgram", "chickpea", "cotton", "grapes", "kidneybeans", "lentil", 
    "maize", "mango", "mothbeans", "mungbean", "muskmelon", "orange", 
    "papaya", "pigeonpeas", "pomegranate", "watermelon"
}

# Master Rajasthan Eligible Crops Set (Excludes coffee, apple, banana, jute, coconut)
RAJASTHAN_MASTER_ELIGIBLE: Set[str] = ALL_ML_CROPS - STRICT_NON_RAJASTHAN_CROPS

# Regional Eligible Crops Map
REGION_CROP_ELIGIBILITY: Dict[str, Set[str]] = {
    "ALL": ALL_ML_CROPS,  # Developer / Testing mode only
    "RAJASTHAN": RAJASTHAN_MASTER_ELIGIBLE,
    "WESTERN_RAJASTHAN": WESTERN_RAJASTHAN_CROPS,
    "EASTERN_RAJASTHAN": EASTERN_RAJASTHAN_CROPS,
}

# Configurable Decision Support Engine Weighting Parameters
RDSE_WEIGHTS: Dict[str, float] = {
    "regional": 25.0,        # Max Regional & District Agro-Climatic Fit (25%)
    "season": 20.0,          # Max Season Match Fit (20%)
    "groundwater": 20.0,     # Max Groundwater Security Fit (20%)
    "weather": 15.0,         # Max Weather Fit (15%)
    "soil": 10.0,            # Max Soil Fit (10%)
    "ml_confidence": 10.0,   # Max ML Classifier Confidence Fit (10%)
}


def get_eligible_crops_for_region(region_name: Optional[str], district_name: Optional[str] = None) -> Set[str]:
    """
    Returns the set of eligible crop names for the specified region and district context.
    Default region is RAJASTHAN. Non-Rajasthan tropical/alpine crops are strictly filtered.
    """
    if not region_name or str(region_name).strip().upper() in ("NONE", "DEFAULT", ""):
        region_name = "RAJASTHAN"
        
    clean_region = str(region_name).strip().upper()
    
    if clean_region == "DEVELOPER":
        return ALL_ML_CROPS

    # If district specified, apply district-level agro-climatic zoning for Rajasthan
    if district_name:
        clean_dist = str(district_name).strip().lower()
        if clean_dist in WESTERN_ARID_DISTRICTS:
            return WESTERN_RAJASTHAN_CROPS
        else:
            return EASTERN_RAJASTHAN_CROPS

    return REGION_CROP_ELIGIBILITY.get(clean_region, RAJASTHAN_MASTER_ELIGIBLE)

