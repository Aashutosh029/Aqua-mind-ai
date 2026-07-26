from typing import Dict, Any, Optional
from app.services.api_client import api_client

class PreferencesService:
    def get_preferences(self, token: str) -> Optional[Dict[str, Any]]:
        try:
            res = api_client.get("users/me/preferences", token=token)
            if res.is_success and res.data:
                return res.data
        except Exception:
            pass
        return None

    def update_preferences(self, token: str, update_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        try:
            res = api_client.put("users/me/preferences", json_data=update_data, token=token)
            if res.is_success and res.data:
                return res.data
        except Exception:
            pass
        return None

preferences_service = PreferencesService()
