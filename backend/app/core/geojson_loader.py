import os
import json
from app.core.logger import logger

class GeoJSONLoader:
    _instance = None
    _cached_geojson = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(GeoJSONLoader, cls).__new__(cls)
        return cls._instance

    def load_geojson(self) -> dict:
        """
        Loads the RAJASTHAN_DISTRICTS.geojson file from disk.
        Caches it in memory to prevent repeated disk I/O.
        """
        if self._cached_geojson is not None:
            return self._cached_geojson

        try:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            file_path = os.path.join(os.path.dirname(os.path.dirname(current_dir)), "data", "districts", "RAJASTHAN_DISTRICTS.geojson")
            
            if not os.path.exists(file_path):
                logger.error(f"[MAPS] GeoJSON file not found at: {file_path}")
                return {}

            with open(file_path, 'r', encoding='utf-8') as f:
                self._cached_geojson = json.load(f)
                
            logger.info(f"[MAPS] Successfully loaded and cached GeoJSON from {file_path}")
            return self._cached_geojson
        except Exception as e:
            logger.error(f"[MAPS] Failed to load GeoJSON: {e}")
            return {}

geojson_loader = GeoJSONLoader()
