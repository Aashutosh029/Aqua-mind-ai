"""
Phase 2 SSOT Idempotent Reference Data Seed Script.

Populates PostgreSQL reference tables:
- districts (33 Rajasthan districts with precise lat/lon)
- crops (19 agronomic crop profiles)
- district_rainfall_baselines (33 district monsoonal Kharif rain baselines)
- region_crop_eligibility (state crop eligibility maps)
- agro_climatic_zones (Rajasthan agro-climatic zones)
"""
import asyncio
import os
import sys
from typing import Dict, Tuple, Any, List

# Add backend directory to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from sqlalchemy import select
from app.database.session import AsyncSessionLocal
from app.models.district import District
from app.models.crop import Crop
from app.models.district_rainfall import DistrictRainfallBaseline
from app.models.region_crop_eligibility import RegionCropEligibility
from app.models.agro_climatic_zone import AgroClimaticZone


# --------------------------------------------------------------------------
# CANONICAL REFERENCE DATA SOURCES
# --------------------------------------------------------------------------

RAJASTHAN_DISTRICT_COORDINATES: Dict[str, Tuple[float, float]] = {
    "ajmer": (26.4499, 74.6399),
    "alwar": (27.5530, 76.6346),
    "banswara": (23.5461, 74.4349),
    "baran": (25.1011, 76.5132),
    "barmer": (25.7532, 71.4181),
    "bharatpur": (27.2152, 77.4920),
    "bhilwara": (25.3475, 74.6363),
    "bikaner": (28.0229, 73.3119),
    "bundi": (25.4415, 75.6469),
    "chittorgarh": (24.8887, 74.6269),
    "churu": (28.2900, 74.9600),
    "dausa": (26.8930, 76.3370),
    "dholpur": (26.7025, 77.8934),
    "dungarpur": (23.8432, 73.7147),
    "hanumangarh": (29.5800, 74.3200),
    "jaipur": (26.9124, 75.7873),
    "jaisalmer": (26.9157, 70.9083),
    "jalore": (25.3453, 72.6160),
    "jhalawar": (24.5973, 76.1610),
    "jhunjhunu": (28.1289, 75.3995),
    "jodhpur": (26.2389, 73.0243),
    "karauli": (26.4990, 77.0210),
    "kota": (25.2138, 75.8648),
    "nagaur": (27.2070, 73.7422),
    "pali": (25.7711, 73.3234),
    "pratapgarh": (24.0300, 74.7800),
    "rajsamand": (25.0700, 73.8800),
    "sawai madhopur": (25.9930, 76.3530),
    "sikar": (27.6094, 75.1398),
    "sirohi": (24.8826, 72.8589),
    "sri ganganagar": (29.9038, 73.8772),
    "tonk": (26.1664, 75.7864),
    "udaipur": (24.5854, 73.7125),
}

DISTRICT_KHARIF_RAINFALL_BASELINE: Dict[str, float] = {
    "jaisalmer": 160.0, "barmer": 220.0, "bikaner": 240.0, "churu": 280.0,
    "jodhpur": 300.0, "nagaur": 320.0, "jalore": 350.0, "ajmer": 420.0,
    "tonk": 480.0, "jaipur": 450.0, "sikar": 380.0, "jhunjhunu": 380.0,
    "pali": 400.0, "sirohi": 500.0, "alwar": 520.0, "dausa": 500.0,
    "udaipur": 650.0, "bhilwara": 580.0, "chittorgarh": 680.0, "bundi": 620.0,
    "kota": 720.0, "baran": 800.0, "jhalawar": 850.0, "banswara": 920.0,
    "dungarpur": 750.0, "pratapgarh": 820.0, "rajsamand": 550.0,
    "sawai madhopur": 580.0, "karauli": 560.0, "bharatpur": 540.0,
    "dholpur": 560.0, "sri ganganagar": 220.0, "hanumangarh": 240.0
}

CROP_AGRONOMIC_PROFILES: Dict[str, Dict[str, Any]] = {
    "mothbeans": {"season": "Kharif", "water": 250.0, "opt_temp": 32.0, "opt_hum": 45.0, "opt_ph": 6.8, "n": 20, "p": 40, "k": 20},
    "mungbean": {"season": "Kharif", "water": 300.0, "opt_temp": 30.0, "opt_hum": 50.0, "opt_ph": 6.5, "n": 20, "p": 40, "k": 20},
    "blackgram": {"season": "Kharif", "water": 350.0, "opt_temp": 29.0, "opt_hum": 55.0, "opt_ph": 6.5, "n": 25, "p": 50, "k": 20},
    "maize": {"season": "Kharif", "water": 500.0, "opt_temp": 26.0, "opt_hum": 65.0, "opt_ph": 6.5, "n": 90, "p": 45, "k": 45},
    "pigeonpeas": {"season": "Kharif", "water": 600.0, "opt_temp": 28.0, "opt_hum": 60.0, "opt_ph": 6.8, "n": 30, "p": 60, "k": 30},
    "kidneybeans": {"season": "Kharif", "water": 450.0, "opt_temp": 22.0, "opt_hum": 55.0, "opt_ph": 5.8, "n": 20, "p": 60, "k": 20},
    "cotton": {"season": "Kharif", "water": 700.0, "opt_temp": 31.0, "opt_hum": 50.0, "opt_ph": 7.2, "n": 120, "p": 60, "k": 60},
    "rice": {"season": "Kharif", "water": 1200.0, "opt_temp": 26.0, "opt_hum": 80.0, "opt_ph": 6.0, "n": 120, "p": 60, "k": 40},
    "papaya": {"season": "Kharif", "water": 800.0, "opt_temp": 28.0, "opt_hum": 70.0, "opt_ph": 6.5, "n": 100, "p": 50, "k": 50},
    "pomegranate": {"season": "Kharif", "water": 600.0, "opt_temp": 33.0, "opt_hum": 40.0, "opt_ph": 7.5, "n": 40, "p": 20, "k": 40},
    "chickpea": {"season": "Rabi", "water": 300.0, "opt_temp": 20.0, "opt_hum": 45.0, "opt_ph": 6.8, "n": 40, "p": 60, "k": 80},
    "lentil": {"season": "Rabi", "water": 350.0, "opt_temp": 18.0, "opt_hum": 50.0, "opt_ph": 6.8, "n": 20, "p": 40, "k": 20},
    "wheat": {"season": "Rabi", "water": 450.0, "opt_temp": 19.0, "opt_hum": 55.0, "opt_ph": 6.5, "n": 100, "p": 50, "k": 40},
    "mustard": {"season": "Rabi", "water": 300.0, "opt_temp": 18.0, "opt_hum": 50.0, "opt_ph": 6.8, "n": 80, "p": 40, "k": 40},
    "grapes": {"season": "Rabi", "water": 700.0, "opt_temp": 22.0, "opt_hum": 60.0, "opt_ph": 6.5, "n": 30, "p": 70, "k": 40},
    "muskmelon": {"season": "Zaid", "water": 300.0, "opt_temp": 33.0, "opt_hum": 40.0, "opt_ph": 6.5, "n": 100, "p": 50, "k": 50},
    "watermelon": {"season": "Zaid", "water": 350.0, "opt_temp": 34.0, "opt_hum": 40.0, "opt_ph": 6.5, "n": 100, "p": 50, "k": 50},
    "mango": {"season": "Perennial", "water": 1000.0, "opt_temp": 30.0, "opt_hum": 50.0, "opt_ph": 6.5, "n": 40, "p": 20, "k": 30},
    "orange": {"season": "Perennial", "water": 900.0, "opt_temp": 27.0, "opt_hum": 55.0, "opt_ph": 6.5, "n": 30, "p": 10, "k": 10},
}

REGION_CROP_ELIGIBILITY: Dict[str, List[str]] = {
    "RAJASTHAN": [
        "blackgram", "chickpea", "cotton", "grapes", "kidneybeans", "lentil", "maize", "mango",
        "mothbeans", "mungbean", "muskmelon", "orange", "papaya", "pigeonpeas", "pomegranate",
        "rice", "watermelon"
    ],
    "KARNATAKA": [
        "coffee", "cotton", "rice", "maize", "coconut", "banana", "mango",
        "pomegranate", "pigeonpeas", "blackgram", "chickpea"
    ],
    "MAHARASHTRA": [
        "cotton", "pomegranate", "grapes", "orange", "maize", "pigeonpeas",
        "chickpea", "rice", "banana", "mango"
    ],
    "PUNJAB": [
        "wheat", "rice", "cotton", "maize", "mustard", "chickpea"
    ]
}

AGRO_CLIMATIC_ZONES = [
    {"code": "I-A", "name": "Arid Western Plain Zone", "desc": "Covers Barmer and parts of Jodhpur"},
    {"code": "I-B", "name": "Irrigated North Western Plain Zone", "desc": "Covers Sri Ganganagar and Hanumangarh"},
    {"code": "I-C", "name": "Hyper Arid Partial Irrigated Zone", "desc": "Covers Bikaner, Jaisalmer, Churu"},
    {"code": "II-A", "name": "Internal Drainage Dry Zone", "desc": "Covers Nagaur, Sikar, Jhunjhunu, Churu"},
    {"code": "II-B", "name": "Luni Basin Transitional Plain Zone", "desc": "Covers Pali, Jalore, Sirohi"},
    {"code": "III-A", "name": "Semi Arid Eastern Plain Zone", "desc": "Covers Jaipur, Ajmer, Dausa, Tonk"},
    {"code": "III-B", "name": "Flood Prone Eastern Plain Zone", "desc": "Covers Alwar, Bharatpur, Dholpur, Karauli, Sawai Madhopur"},
    {"code": "IV-A", "name": "Sub-Humid Southern Plain Zone", "desc": "Covers Bhilwara, Rajsamand, Udaipur, Chittorgarh"},
    {"code": "IV-B", "name": "Humid Southern Plain Zone", "desc": "Covers Dungarpur, Banswara, Pratapgarh"},
    {"code": "V", "name": "Humid South Eastern Plain Zone", "desc": "Covers Kota, Bundi, Baran, Jhalawar"},
]


async def seed_reference_data():
    """Idempotent reference data seeding workflow."""
    print("[SEED] Initiating Phase 2 SSOT reference data seeding...")
    
    async with AsyncSessionLocal() as db:
        # 1. Seed / Update Districts with Lat/Lng
        print("[SEED] Seeding Districts and spatial coordinates...")
        existing_districts = (await db.execute(select(District))).scalars().all()
        district_map = {d.district_name.lower().strip(): d for d in existing_districts}
        
        district_count = 0
        for name, coords in RAJASTHAN_DISTRICT_COORDINATES.items():
            formatted_name = name.title()
            if name in district_map:
                d = district_map[name]
                d.latitude = coords[0]
                d.longitude = coords[1]
                d.state = "Rajasthan"
            else:
                d = District(
                    district_name=formatted_name,
                    state="Rajasthan",
                    latitude=coords[0],
                    longitude=coords[1]
                )
                db.add(d)
                district_map[name] = d
            district_count += 1
            
        await db.commit()
        
        # Re-fetch districts to ensure IDs are assigned
        existing_districts = (await db.execute(select(District))).scalars().all()
        district_map = {d.district_name.lower().strip(): d for d in existing_districts}
        print(f"[SEED] Successfully updated/seeded {district_count} Districts.")

        # 2. Seed / Update Crops with Agronomic Profiles
        print("[SEED] Seeding Crops and agronomic profiles...")
        existing_crops = (await db.execute(select(Crop))).scalars().all()
        crop_map = {c.crop_name.lower().strip(): c for c in existing_crops}

        crop_count = 0
        for crop_key, profile in CROP_AGRONOMIC_PROFILES.items():
            formatted_name = crop_key.lower().strip()
            if formatted_name in crop_map:
                c = crop_map[formatted_name]
                c.season = profile["season"]
                c.water_requirement = profile["water"]
                c.optimal_temperature = profile.get("opt_temp")
                c.optimal_humidity = profile.get("opt_hum")
                c.optimal_ph = profile.get("opt_ph")
                c.nitrogen_requirement = profile.get("n")
                c.phosphorus_requirement = profile.get("p")
                c.potassium_requirement = profile.get("k")
            else:
                c = Crop(
                    crop_name=formatted_name,
                    season=profile["season"],
                    water_requirement=profile["water"],
                    optimal_temperature=profile.get("opt_temp"),
                    optimal_humidity=profile.get("opt_hum"),
                    optimal_ph=profile.get("opt_ph"),
                    nitrogen_requirement=profile.get("n"),
                    phosphorus_requirement=profile.get("p"),
                    potassium_requirement=profile.get("k")
                )
                db.add(c)
                crop_map[formatted_name] = c
            crop_count += 1

        await db.commit()
        print(f"[SEED] Successfully updated/seeded {crop_count} Crops.")

        # 3. Seed District Kharif Rainfall Baselines
        print("[SEED] Seeding District Rainfall Baselines...")
        existing_rain = (await db.execute(select(DistrictRainfallBaseline))).scalars().all()
        rain_map = {r.district_id: r for r in existing_rain}

        rain_count = 0
        for dist_key, base_rain in DISTRICT_KHARIF_RAINFALL_BASELINE.items():
            dist_obj = district_map.get(dist_key)
            if not dist_obj:
                continue
            
            if dist_obj.id in rain_map:
                r = rain_map[dist_obj.id]
                r.baseline_rainfall_mm = base_rain
                r.season = "Kharif"
            else:
                r = DistrictRainfallBaseline(
                    district_id=dist_obj.id,
                    season="Kharif",
                    baseline_rainfall_mm=base_rain
                )
                db.add(r)
                rain_map[dist_obj.id] = r
            rain_count += 1

        await db.commit()
        print(f"[SEED] Successfully updated/seeded {rain_count} District Rainfall Baselines.")

        # 4. Seed Region Crop Eligibility
        print("[SEED] Seeding Region Crop Eligibility mappings...")
        existing_eligibility = (await db.execute(select(RegionCropEligibility))).scalars().all()
        elig_set = {(e.region_name.upper(), e.crop_name.lower().strip()) for e in existing_eligibility}

        elig_count = 0
        for region, crops in REGION_CROP_ELIGIBILITY.items():
            for c_name in crops:
                norm_c = c_name.lower().strip()
                norm_r = region.upper()
                if (norm_r, norm_c) not in elig_set:
                    rec = RegionCropEligibility(region_name=norm_r, crop_name=norm_c)
                    db.add(rec)
                    elig_set.add((norm_r, norm_c))
                    elig_count += 1

        await db.commit()
        print(f"[SEED] Successfully inserted {elig_count} new Region Crop Eligibility mappings.")

        # 5. Seed Agro-Climatic Zones
        print("[SEED] Seeding Agro-Climatic Zones...")
        existing_zones = (await db.execute(select(AgroClimaticZone))).scalars().all()
        zone_map = {z.zone_code: z for z in existing_zones}

        zone_count = 0
        for z_data in AGRO_CLIMATIC_ZONES:
            z_code = z_data["code"]
            if z_code in zone_map:
                z = zone_map[z_code]
                z.zone_name = z_data["name"]
                z.description = z_data["desc"]
            else:
                z = AgroClimaticZone(
                    zone_code=z_code,
                    zone_name=z_data["name"],
                    description=z_data["desc"]
                )
                db.add(z)
                zone_map[z_code] = z
            zone_count += 1

        await db.commit()
        print(f"[SEED] Successfully updated/seeded {zone_count} Agro-Climatic Zones.")
        print("[SEED] Phase 2 SSOT reference data seeding complete!\n")


if __name__ == "__main__":
    asyncio.run(seed_reference_data())
