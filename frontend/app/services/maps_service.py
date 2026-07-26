from typing import Optional, Dict, Any
from app.services.api_client import api_client

class MapsService:
    """
    Service for fetching aggregated map summaries and GeoJSON geometries.
    """
    
    def get_map_summary(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Fetches the aggregated summary for all districts.
        """
        try:
            res = api_client.get("maps/summary", token=token)
            if res.is_success and res.data:
                return res.data
        except Exception:
            pass
        return None

    def get_geojson(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Fetches the raw Rajasthan District GeoJSON from the backend.
        """
        try:
            res = api_client.get("maps/geojson", token=token)
            if res.is_success and res.data:
                return res.data
        except Exception:
            pass
        return None

maps_service = MapsService()
