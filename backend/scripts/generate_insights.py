import pandas as pd
import numpy as np
from scipy.stats import linregress
import json

def generate_insights():
    # Load dataset
    url = "https://drive.google.com/uc?export=download&id=13FH_J1g8VWW5G8tsof5tisVMyghuAlRk"
    df = pd.read_csv(url)
    
    # Identify columns
    col_map = {}
    for col in df.columns:
        c_lower = col.lower()
        if "district" in c_lower: col_map["district"] = col
        elif "station" in c_lower: col_map["station"] = col
        elif "level" in c_lower or "depth" in c_lower: col_map["level"] = col
        elif "time" in c_lower or "date" in c_lower: col_map["time"] = col

    df['District'] = df[col_map['district']].astype(str).str.strip().str.title()
    df['Parsed_Date'] = pd.to_datetime(df[col_map['time']], errors='coerce')
    df['Year'] = df['Parsed_Date'].dt.year
    df['Month'] = df['Parsed_Date'].dt.month
    df['Numeric_Level'] = pd.to_numeric(df[col_map['level']], errors='coerce')
    
    # Identify sentinels
    sentinels = [-999, -999.9, -1000, 9999, 99999]
    invalid_mask = df['Numeric_Level'].isin(sentinels)
    
    # Create clean numeric column for stats
    df_clean = df.copy()
    df_clean.loc[invalid_mask, 'Numeric_Level'] = np.nan
    
    # 1. District Insights
    dist_stats = df_clean.groupby('District')['Numeric_Level'].agg(['mean', 'std', 'count']).reset_index()
    dist_total = df_clean.groupby('District').size().reset_index(name='total_records')
    dist_stats = pd.merge(dist_stats, dist_total, on='District')
    dist_stats['coverage_pct'] = (dist_stats['count'] / dist_stats['total_records']) * 100
    
    dist_stats = dist_stats.dropna(subset=['mean', 'std'])
    deepest = dist_stats.sort_values('mean', ascending=False).head(3)[['District', 'mean']].to_dict(orient='records')
    shallowest = dist_stats.sort_values('mean', ascending=True).head(3)[['District', 'mean']].to_dict(orient='records')
    highest_var = dist_stats.sort_values('std', ascending=False).head(3)[['District', 'std']].to_dict(orient='records')
    best_coverage = dist_stats.sort_values('coverage_pct', ascending=False).head(3)[['District', 'coverage_pct']].to_dict(orient='records')
    worst_coverage = dist_stats.sort_values('coverage_pct', ascending=True).head(3)[['District', 'coverage_pct']].to_dict(orient='records')

    # 2. Temporal Insights
    annual = df_clean.groupby(['District', 'Year'])['Numeric_Level'].mean().reset_index()
    temporal = []
    global_annual = df_clean.groupby('Year')['Numeric_Level'].mean().reset_index()
    
    if len(global_annual) > 1:
        slope, _, _, _, _ = linregress(global_annual['Year'], global_annual['Numeric_Level'])
        global_trend = "Declining" if slope > 0 else "Improving" if slope < 0 else "Stable"
    else:
        global_trend = "Unknown"
        
    for dist in annual['District'].unique():
        d_data = annual[annual['District'] == dist].sort_values('Year')
        if len(d_data) > 3:
            s, _, _, _, _ = linregress(d_data['Year'], d_data['Numeric_Level'])
            spread = d_data['Numeric_Level'].max() - d_data['Numeric_Level'].min()
            temporal.append({"District": dist, "slope": s, "spread": spread, "years_covered": len(d_data)})
            
    temp_df = pd.DataFrame(temporal)
    sustained_decline = temp_df.sort_values('slope', ascending=False).head(3)['District'].tolist()
    most_stable = temp_df.sort_values('spread', ascending=True).head(3)['District'].tolist()
    
    # 3. Seasonal Insights
    pre_monsoon = df_clean[df_clean['Month'].isin([5, 6])]['Numeric_Level'].mean()
    post_monsoon = df_clean[df_clean['Month'].isin([10, 11])]['Numeric_Level'].mean()
    recharge = pre_monsoon - post_monsoon if not pd.isna(pre_monsoon) and not pd.isna(post_monsoon) else 0

    # 4. Data Quality Insights
    sparse_telemetry = dist_stats.sort_values('total_records', ascending=True).head(3)[['District', 'total_records']].to_dict(orient='records')
    station_sentinels = df[invalid_mask].groupby(col_map['station']).size().reset_index(name='invalid_count')
    worst_stations = station_sentinels.sort_values('invalid_count', ascending=False).head(3).rename(columns={col_map['station']: 'Station'}).to_dict(orient='records')
    
    missing_years = list(set(range(1991, 2021)) - set(global_annual['Year'].dropna().astype(int).tolist()))
    
    # 5. Application Readiness
    # Best ML: high years covered, low variance, high coverage
    ml_targets = temp_df.merge(dist_stats, on='District')
    ml_prime = ml_targets[(ml_targets['years_covered'] >= 20) & (ml_targets['coverage_pct'] > 80)].sort_values('std', ascending=True).head(3)['District'].tolist()
    low_conf = ml_targets[(ml_targets['years_covered'] < 10) | (ml_targets['coverage_pct'] < 50)].sort_values('coverage_pct', ascending=True).head(3)['District'].tolist()

    insights = {
        "District": {
            "Deepest": deepest,
            "Shallowest": shallowest,
            "Highest_Variability": highest_var,
            "Best_Coverage": best_coverage,
            "Worst_Coverage": worst_coverage
        },
        "Temporal": {
            "Global_Trend": global_trend,
            "Sustained_Decline": sustained_decline,
            "Most_Stable": most_stable
        },
        "Seasonal": {
            "Pre_Monsoon_Avg": round(pre_monsoon, 2) if not pd.isna(pre_monsoon) else "N/A",
            "Post_Monsoon_Avg": round(post_monsoon, 2) if not pd.isna(post_monsoon) else "N/A",
            "Recharge_Volume_Meters": round(recharge, 2) if not pd.isna(recharge) else "N/A"
        },
        "Data_Quality": {
            "Sparse_Telemetry": sparse_telemetry,
            "Missing_Global_Years": missing_years,
            "Worst_Stations_Sentinels": worst_stations
        },
        "Application_Readiness": {
            "ML_Prime_Targets": ml_prime,
            "Low_Confidence_Targets": low_conf
        }
    }
    
    import os
    # Ensure outputs directory exists
    os.makedirs('outputs/reports', exist_ok=True)
    with open('outputs/reports/dataset_insights.json', 'w') as f:
        json.dump(insights, f, indent=2)
        
    print(json.dumps(insights, indent=2))
    print("\\nSuccess: Insights saved to outputs/reports/dataset_insights.json")

if __name__ == "__main__":
    generate_insights()
