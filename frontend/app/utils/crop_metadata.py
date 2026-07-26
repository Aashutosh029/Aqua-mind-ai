"""
Static Crop Metadata Dictionary for ML Recommendation mapping.
Provides rich display information (Growing Period, Yield, Soil, Climate)
which is not stored in the core database schemas.
"""

CROP_METADATA = {
    "rice": {
        "growing_period": "120-150 Days",
        "expected_yield": "3500-5000 kg/ha",
        "soil": "Clay / Clay Loam",
        "climate": "Tropical",
        "water_requirement": 1200
    },
    "maize": {
        "growing_period": "90-110 Days",
        "expected_yield": "2500-4000 kg/ha",
        "soil": "Well-drained Loam",
        "climate": "Warm Temperate",
        "water_requirement": 500
    },
    "chickpea": {
        "growing_period": "90-100 Days",
        "expected_yield": "900-1200 kg/ha",
        "soil": "Sandy Loam / Clay",
        "climate": "Cool / Dry Winter",
        "water_requirement": 250
    },
    "kidneybeans": {
        "growing_period": "85-100 Days",
        "expected_yield": "1200-1500 kg/ha",
        "soil": "Well-drained Loam",
        "climate": "Temperate",
        "water_requirement": 400
    },
    "pigeonpeas": {
        "growing_period": "120-180 Days",
        "expected_yield": "1500-2000 kg/ha",
        "soil": "Deep Loam",
        "climate": "Tropical",
        "water_requirement": 600
    },
    "mothbeans": {
        "growing_period": "70-90 Days",
        "expected_yield": "400-800 kg/ha",
        "soil": "Sandy / Arid",
        "climate": "Hot and Dry",
        "water_requirement": 150
    },
    "mungbean": {
        "growing_period": "60-70 Days",
        "expected_yield": "800-1200 kg/ha",
        "soil": "Well-drained Loam",
        "climate": "Warm and Humid",
        "water_requirement": 350
    },
    "blackgram": {
        "growing_period": "70-90 Days",
        "expected_yield": "900-1100 kg/ha",
        "soil": "Clay Loam",
        "climate": "Warm Tropical",
        "water_requirement": 400
    },
    "lentil": {
        "growing_period": "110-140 Days",
        "expected_yield": "1000-1500 kg/ha",
        "soil": "Sandy Loam",
        "climate": "Cool Temperate",
        "water_requirement": 250
    },
    "pomegranate": {
        "growing_period": "Perennial",
        "expected_yield": "15-20 T/ha",
        "soil": "Well-drained Sandy",
        "climate": "Semi-Arid",
        "water_requirement": 650
    },
    "banana": {
        "growing_period": "12-14 Months",
        "expected_yield": "30-50 T/ha",
        "soil": "Deep Rich Loamy",
        "climate": "Highly Humid",
        "water_requirement": 2000
    },
    "mango": {
        "growing_period": "Perennial",
        "expected_yield": "10-15 T/ha",
        "soil": "Alluvial Loam",
        "climate": "Subtropical",
        "water_requirement": 900
    },
    "grapes": {
        "growing_period": "Perennial",
        "expected_yield": "20-25 T/ha",
        "soil": "Sandy Loam",
        "climate": "Mediterranean",
        "water_requirement": 700
    },
    "watermelon": {
        "growing_period": "70-90 Days",
        "expected_yield": "20-30 T/ha",
        "soil": "Sandy Loam",
        "climate": "Hot and Dry",
        "water_requirement": 450
    },
    "muskmelon": {
        "growing_period": "80-100 Days",
        "expected_yield": "15-20 T/ha",
        "soil": "Sandy / Loamy",
        "climate": "Warm and Sunny",
        "water_requirement": 400
    },
    "apple": {
        "growing_period": "Perennial",
        "expected_yield": "10-20 T/ha",
        "soil": "Well-drained Loam",
        "climate": "Cool Temperate",
        "water_requirement": 800
    },
    "orange": {
        "growing_period": "Perennial",
        "expected_yield": "15-20 T/ha",
        "soil": "Light Loam",
        "climate": "Subtropical",
        "water_requirement": 1000
    },
    "papaya": {
        "growing_period": "9-12 Months",
        "expected_yield": "40-60 T/ha",
        "soil": "Sandy Loam",
        "climate": "Tropical",
        "water_requirement": 1500
    },
    "coconut": {
        "growing_period": "Perennial",
        "expected_yield": "10-12 T/ha",
        "soil": "Coastal Alluvial",
        "climate": "Humid Tropical",
        "water_requirement": 1500
    },
    "cotton": {
        "growing_period": "150-180 Days",
        "expected_yield": "2000-2500 kg/ha",
        "soil": "Black Cotton / Clay",
        "climate": "Warm Tropical",
        "water_requirement": 800
    },
    "jute": {
        "growing_period": "120-150 Days",
        "expected_yield": "2500-3000 kg/ha",
        "soil": "Alluvial",
        "climate": "Hot and Humid",
        "water_requirement": 1500
    },
    "coffee": {
        "growing_period": "Perennial",
        "expected_yield": "1000-2000 kg/ha",
        "soil": "Deep Lateritic",
        "climate": "Cool Tropical",
        "water_requirement": 1800
    }
}
