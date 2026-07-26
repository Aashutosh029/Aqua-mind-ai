from typing import List, Dict, Any
from app.services.api_client import api_client

class DistrictService:
    def get_districts(self, token: str) -> List[Dict[str, Any]]:
        try:
            res = api_client.get("districts/", token=token)
            if res.is_success and res.data:
                return res.data
        except Exception:
            pass
        return []

district_service = DistrictService()
