"""
Token Storage Component for AquaMind AI Frontend.
Manages JWT saving, loading, clearing, and client-side expiration checks.
"""
from abc import ABC, abstractmethod
from typing import Optional
import base64
import json
import os
import time
from app.state.session_state import session_state, SessionKeys


class BaseTokenStorage(ABC):
    """
    Abstract Base Class for auth token storage.
    Enables replacement of storage mechanisms (e.g. cookie storage, local storage) later.
    """
    
    @abstractmethod
    def save_token(self, token: str, refresh_token: Optional[str] = None) -> None:
        """Saves authorization tokens to storage."""
        pass

    @abstractmethod
    def load_token(self) -> Optional[str]:
        """Loads authorization access token from storage."""
        pass

    @abstractmethod
    def load_refresh_token(self) -> Optional[str]:
        """Loads authorization refresh token from storage."""
        pass

    @abstractmethod
    def clear_tokens(self) -> None:
        """Removes all stored authorization tokens."""
        pass

    @abstractmethod
    def is_token_expired(self) -> bool:
        """Checks if the active token has expired."""
        pass


class FilesystemTokenStorage(BaseTokenStorage):
    """
    Concrete token storage implementation that persists tokens to a local cache file.
    This guarantees that the user session is preserved even after browser reloads,
    WebSocket disconnects, or Streamlit server restarts.
    """
    def __init__(self, filepath: str = ".token_cache.json") -> None:
        # Resolve path to the frontend root directory
        current_dir = os.path.dirname(os.path.abspath(__file__))
        self.filepath = os.path.abspath(os.path.join(current_dir, "..", "..", filepath))

    def _read_cache(self) -> dict:
        if not os.path.exists(self.filepath):
            return {}
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def _write_cache(self, data: dict) -> None:
        try:
            os.makedirs(os.path.dirname(self.filepath), exist_ok=True)
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception:
            pass

    def save_token(self, token: str, refresh_token: Optional[str] = None) -> None:
        # 1. Sync to session state (for quick in-memory access)
        session_state.set(SessionKeys.AUTH_TOKEN, token)
        if refresh_token:
            session_state.set("refresh_token", refresh_token)
            
        # 2. Save to local cache file
        cache = {
            "access_token": token,
            "refresh_token": refresh_token
        }
        self._write_cache(cache)

    def load_token(self) -> Optional[str]:
        # Try session state first
        token = session_state.get(SessionKeys.AUTH_TOKEN)
        if token:
            return token
            
        # Fallback to local cache file
        cache = self._read_cache()
        token = cache.get("access_token")
        if token:
            # Re-sync back to session state
            session_state.set(SessionKeys.AUTH_TOKEN, token)
        return token

    def load_refresh_token(self) -> Optional[str]:
        token = session_state.get("refresh_token")
        if token:
            return token
            
        cache = self._read_cache()
        token = cache.get("refresh_token")
        if token:
            session_state.set("refresh_token", token)
        return token

    def clear_tokens(self) -> None:
        session_state.set(SessionKeys.AUTH_TOKEN, None)
        session_state.set("refresh_token", None)
        if os.path.exists(self.filepath):
            try:
                os.remove(self.filepath)
            except Exception:
                pass

    def _parse_expiration(self, token: str) -> float:
        """Decodes JWT payload header securely to extract expiration time without external libraries."""
        try:
            parts = token.split(".")
            if len(parts) != 3:
                return 0.0
            
            # Base64 decode the payload segment
            payload = parts[1]
            # Add padding
            payload += "=" * (4 - len(payload) % 4)
            decoded_bytes = base64.urlsafe_b64decode(payload)
            payload_data = json.loads(decoded_bytes.decode("utf-8"))
            
            return float(payload_data.get("exp", 0.0))
        except Exception:
            return 0.0

    def is_token_expired(self) -> bool:
        token = self.load_token()
        if not token:
            return True
            
        exp_time = self._parse_expiration(token)
        if exp_time == 0.0:
            # If no exp claim exists, assume token is invalid/expired
            return True
            
        # Give a 10-second margin buffer for network times
        return time.time() + 10 >= exp_time


# Central token storage singleton instance
token_storage = FilesystemTokenStorage()
