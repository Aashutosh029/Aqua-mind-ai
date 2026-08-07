import asyncio
import pandas as pd
import datetime
import os
import sys

# Add backend directory to sys.path so we can import from app
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.database.session import AsyncSessionLocal
from app.models.groundwater import Groundwater
from app.models.district import District
from sqlalchemy import select, text

async def seed_groundwater_data():
    candidate_paths = [
        '/app/data/groundwater/gwl_tel_6_hourly_rajasthan_gw_rj_2021_2025.csv',
        'backend/data/groundwater/gwl_tel_6_hourly_rajasthan_gw_rj_2021_2025.csv',
        '/app/data/groundwater/Rajasthan-GW_Data_From_1991_to_2020.csv',
        'backend/data/groundwater/Rajasthan-GW_Data_From_1991_to_2020.csv',
    ]
    csv_path = None
    for p in candidate_paths:
        if os.path.exists(p):
            csv_path = p
            break

    if not csv_path:
        print(f"No groundwater CSV file found in candidates: {candidate_paths}")
        return

    print(f"Loading CSV from {csv_path}...")
    df = pd.read_csv(csv_path)
    
    # Pre-process district names in CSV
    # We strip and title-case them.
    df['normalized_district'] = df['District'].astype(str).str.strip().str.title()

    # Identify water level measurement column name
    wl_col = None
    for candidate_col in [
        'Groundwater Level Telemetry 6 Hourly (meter)',
        'Groundwater Level Telemetry Quadridaily (meter)',
        'Water Level (m bgl)',
        'groundwater_level_telemetry_6_hourly_(meter)',
        'groundwater_level_telemetry_quadridaily_(meter)',
    ]:
        if candidate_col in df.columns:
            wl_col = candidate_col
            break

    if not wl_col:
        print(f"Could not identify water level column in CSV columns: {list(df.columns)}")
        return

    print(f"Using water level measurement column: '{wl_col}'")

    async with AsyncSessionLocal() as db:
        print("Fetching existing districts...")
        result = await db.execute(select(District))
        districts = result.scalars().all()
        district_map = {d.district_name.strip().lower(): d.id for d in districts}
        
        # Ensure all unique districts from the CSV exist in the database
        csv_districts = df['normalized_district'].unique()
        new_districts = []
        for d_name in csv_districts:
            d_lower = d_name.lower()
            if d_lower not in district_map and d_lower != 'nan':
                # Create the missing district
                new_d = District(
                    district_name=d_name,
                    state="Rajasthan",
                    latitude=0.0,
                    longitude=0.0
                )
                db.add(new_d)
                new_districts.append(new_d)
                
        if new_districts:
            print(f"Adding {len(new_districts)} missing districts to the database...")
            await db.commit()
            # Re-fetch to update the map with the new IDs
            result = await db.execute(select(District))
            districts = result.scalars().all()
            district_map = {d.district_name.strip().lower(): d.id for d in districts}

        print(f"Found {len(district_map)} districts in DB after sync.")

        print("Clearing old groundwater records...")
        await db.execute(text('TRUNCATE TABLE groundwater RESTART IDENTITY CASCADE'))
        await db.commit()
        print("Truncated groundwater table.")

        print("Parsing and inserting records...")
        count = 0
        
        for _, row in df.iterrows():
            dist_lower = str(row['normalized_district']).lower()
            district_id = district_map.get(dist_lower)
                    
            if not district_id:
                continue
                
            try:
                wl = float(row[wl_col])
            except:
                continue

            try:
                date_str = str(row['Data Acquisition Time'])
                if len(date_str) == 4:
                    dt = datetime.datetime(int(date_str), 1, 1)
                else:
                    dt = pd.to_datetime(date_str).to_pydatetime()
            except:
                dt = datetime.datetime(2020, 1, 1)

            # The dataset specifies Agency as "Rajasthan GW" or similar. We can extract it directly.
            agency = str(row.get('Agency', 'Rajasthan GW'))

            gw_record = Groundwater(
                district_id=district_id,
                measurement_date=dt,
                water_level=wl,
                source=agency
            )
            db.add(gw_record)
            count += 1
            
            if count % 1000 == 0:
                await db.commit()
                print(f"Inserted {count} records...")

        await db.commit()
        print(f"Finished seeding {count} groundwater records!")

if __name__ == "__main__":
    asyncio.run(seed_groundwater_data())
