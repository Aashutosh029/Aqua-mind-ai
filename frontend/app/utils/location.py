"""
Location Utilities for AquaMind AI Frontend.
Provides consistent fallback data, canonical district name normalization,
and unified location selector component across all application modules.
"""
import streamlit as st
from typing import List, Dict, Any, Tuple
from app.state.session_state import session_state, SessionKeys
from app.services import api_client

# Complete list of 33 Canonical Rajasthan Districts
RAJASTHAN_DISTRICTS = [
    "Ajmer", "Alwar", "Banswara", "Baran", "Barmer", "Bharatpur", "Bhilwara", 
    "Bikaner", "Bundi", "Chittorgarh", "Churu", "Dausa", "Dholpur", "Dungarpur", 
    "Hanumangarh", "Jaipur", "Jaisalmer", "Jalore", "Jhalawar", "Jhunjhunu", 
    "Jodhpur", "Karauli", "Kota", "Nagaur", "Pali", "Pratapgarh", "Rajsamand", 
    "Sawai Madhopur", "Sikar", "Sirohi", "Sri Ganganagar", "Tonk", "Udaipur"
]

# Canonical District Alias Normalization Dictionary (ISSUE 1)
# Maps duplicate aliases to official canonical Rajasthan district names
DISTRICT_ALIASES = {
    "jodhpur city": "Jodhpur",
    "jodhpur": "Jodhpur",
    "jaipur city": "Jaipur",
    "jaipur": "Jaipur",
    "chittaurgarh": "Chittorgarh",
    "chittorgarh": "Chittorgarh",
    "ganganagar": "Sri Ganganagar",
    "sri ganganagar": "Sri Ganganagar",
    "shri ganganagar": "Sri Ganganagar",
    "sawaimadhopur": "Sawai Madhopur",
    "sawai madhopur": "Sawai Madhopur",
    "dungarpur": "Dungarpur",
    "jalor": "Jalore",
    "jalore": "Jalore"
}


def get_canonical_district_name(raw_name: str) -> str:
    """
    Normalizes any raw district name or duplicate alias (e.g., 'Jodhpur City' -> 'Jodhpur')
    to its canonical Rajasthan district name.
    """
    if not raw_name:
        return "Ajmer"
    clean = str(raw_name).strip().lower()
    return DISTRICT_ALIASES.get(clean, str(raw_name).strip().title())


def get_districts(token: str) -> List[Dict[str, Any]]:
    """
    Fetches districts from API and normalizes them through canonical district mapping.
    Ensures duplicate aliases (e.g. Jodhpur City) collapse into single canonical district entries.
    """
    raw_districts = []
    try:
        res = api_client.get("districts", token=token)
        if res.is_success and res.data:
            raw_districts = res.data
    except Exception:
        pass
        
    # If API failed or returned 0 districts, generate fallback list
    if not raw_districts:
        raw_districts = [{"id": i + 1, "name": d} for i, d in enumerate(RAJASTHAN_DISTRICTS)]
        
    # De-duplicate by canonical district name
    canonical_map: Dict[str, Dict[str, Any]] = {}
    
    for item in raw_districts:
        original_name = item.get("district_name") or item.get("name") or ""
        canon_name = get_canonical_district_name(original_name)
        
        if canon_name not in canonical_map:
            canonical_map[canon_name] = {
                "id": item.get("id", len(canonical_map) + 1),
                "name": canon_name,
                "district_name": canon_name
            }
            
    # Ensure ALL 33 canonical districts exist in the map
    fake_id_start = -1
    for canon_name in RAJASTHAN_DISTRICTS:
        if canon_name not in canonical_map:
            canonical_map[canon_name] = {
                "id": fake_id_start,
                "name": canon_name,
                "district_name": canon_name,
                "is_fake": True
            }
            fake_id_start -= 1
            
    # Return list sorted alphabetically by canonical name
    districts = sorted(list(canonical_map.values()), key=lambda x: x["name"])
    return districts


def render_location_selector(token: str, key_prefix: str) -> Tuple[int, str]:
    """
    Renders a unified location selector that respects session state across pages using canonical names.
    Returns:
        Tuple[district_id, canonical_district_name]
    """
    districts = get_districts(token)
    district_names = [d["name"] for d in districts]
    
    # Single Source of Truth lookup from session state
    saved_id = session_state.get(SessionKeys.SELECTED_DISTRICT_ID)
    saved_name = session_state.get("selected_district") or session_state.get("map_selected_district_name") or session_state.get("SELECTED_DISTRICT_NAME")
    
    # Find index of saved district, default to 0 (Ajmer)
    default_index = 0
    if saved_id is not None:
        for idx, d in enumerate(districts):
            if d.get("id") == saved_id:
                default_index = idx
                break
    elif saved_name:
        canon_saved = get_canonical_district_name(saved_name)
        for idx, d in enumerate(districts):
            if d.get("name") == canon_saved:
                default_index = idx
                break
                
    selected_name = st.selectbox(
        "Search or Select a Rajasthan District",
        options=district_names,
        index=default_index,
        key=f"{key_prefix}_district_select"
    )
    
    canon_selected_name = get_canonical_district_name(selected_name)
    
    # Get the corresponding dictionary for the selected name
    selected_dist = next((d for d in districts if d["name"] == canon_selected_name), districts[0])
    district_id = selected_dist["id"]
    
    # Lazy Registration: If district is missing in DB, register it now
    if selected_dist.get("is_fake"):
        try:
            res = api_client.post("districts/", json_data={"district_name": canon_selected_name}, token=token)
            if res.is_success and res.data:
                district_id = res.data.get("id", district_id)
        except Exception:
            pass
    
    # Single Source of Truth: Save selected ID and canonical name back to session state
    session_state.set(SessionKeys.SELECTED_DISTRICT_ID, district_id)
    session_state.set("selected_district", canon_selected_name)
    session_state.set("map_selected_district_name", canon_selected_name)
    session_state.set("SELECTED_DISTRICT_NAME", canon_selected_name)
    
    return district_id, canon_selected_name
