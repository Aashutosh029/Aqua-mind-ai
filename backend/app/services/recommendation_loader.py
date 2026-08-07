"""
Recommendation Knowledge Base Loader Module.

Module: backend/app/services/recommendation_loader.py

Loads, validates, and caches groundwater recommendation rules from external
JSON configuration files located in backend/app/knowledge/groundwater/.
Provides thread-safe singleton access and strict schema validation.
"""

import json
import logging
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("aquamind.services.recommendation_loader")

# Valid stress levels and risk level mappings
VALID_STRESS_LEVELS = {"Safe", "Semi-Critical", "Critical", "Over-Exploited"}
VALID_RISK_LEVELS = {"LOW", "MODERATE", "HIGH", "VERY_HIGH"}
REQUIRED_FIELDS = {
    "stress_level",
    "risk_level",
    "groundwater",
    "irrigation",
    "crop",
    "conservation",
    "summary",
}


# --------------------------------------------------------------------------
# Custom Exception Hierarchy
# --------------------------------------------------------------------------

class KnowledgeBaseError(Exception):
    """Base exception class for Knowledge Base errors."""
    pass


class MissingKnowledgeFileError(KnowledgeBaseError):
    """Raised when a required knowledge base JSON file is missing."""
    pass


class InvalidKnowledgeFileError(KnowledgeBaseError):
    """Raised when a knowledge base JSON file is malformed or unparseable."""
    pass


class KnowledgeBaseValidationError(KnowledgeBaseError):
    """Raised when knowledge base content fails schema/field validation rules."""
    pass


# --------------------------------------------------------------------------
# Recommendation Loader Implementation
# --------------------------------------------------------------------------

class RecommendationLoader:
    """Thread-safe Singleton Loader for Groundwater Recommendation Knowledge Base."""

    _instance: Optional["RecommendationLoader"] = None
    _instance_lock = threading.Lock()

    def __new__(cls, knowledge_dir: Optional[Path] = None) -> "RecommendationLoader":
        with cls._instance_lock:
            if cls._instance is None:
                cls._instance = super(RecommendationLoader, cls).__new__(cls)
                cls._instance._cache = None
                cls._instance._district_groups_cache = None
                cls._instance._lock = threading.Lock()
                cls._instance._knowledge_dir = knowledge_dir
            return cls._instance

    def __init__(self, knowledge_dir: Optional[Path] = None) -> None:
        self._knowledge_dir = knowledge_dir

    @staticmethod
    def _resolve_knowledge_dir() -> Path:
        base_dir = Path(__file__).resolve().parent.parent
        return base_dir / "knowledge" / "groundwater"

    @property
    def knowledge_directory(self) -> Path:
        if self._knowledge_dir is not None:
            return Path(self._knowledge_dir)
        return self._resolve_knowledge_dir()

    def clear_cache(self) -> None:
        """Clear cached knowledge base in memory."""
        with self._lock:
            self._cache = None
            self._district_groups_cache = None

    def validate_recommendation_dict(self, data: Dict[str, Any], source_label: str) -> None:
        """Validate required fields, data types, and values in recommendation dictionary."""
        if not isinstance(data, dict):
            raise KnowledgeBaseValidationError(f"Knowledge file '{source_label}' must contain a JSON object.")

        # Check required fields presence
        missing_fields = REQUIRED_FIELDS - set(data.keys())
        if missing_fields:
            raise KnowledgeBaseValidationError(
                f"Knowledge file '{source_label}' is missing required fields: {sorted(list(missing_fields))}."
            )

        # Validate stress_level
        stress_level = data.get("stress_level")
        if not isinstance(stress_level, str) or stress_level.strip() not in VALID_STRESS_LEVELS:
            raise KnowledgeBaseValidationError(
                f"Knowledge file '{source_label}' contains invalid stress_level '{stress_level}'. "
                f"Expected one of {sorted(list(VALID_STRESS_LEVELS))}."
            )

        # Validate risk_level
        risk_level = data.get("risk_level")
        if not isinstance(risk_level, str) or risk_level.strip() not in VALID_RISK_LEVELS:
            raise KnowledgeBaseValidationError(
                f"Knowledge file '{source_label}' contains invalid risk_level '{risk_level}'. "
                f"Expected one of {sorted(list(VALID_RISK_LEVELS))}."
            )

        # Validate recommendation lists (must be non-empty list of non-empty strings)
        list_fields = ["groundwater", "irrigation", "crop", "conservation"]
        for field in list_fields:
            field_val = data.get(field)
            if not isinstance(field_val, list) or len(field_val) == 0:
                raise KnowledgeBaseValidationError(
                    f"Knowledge file '{source_label}' field '{field}' must be a non-empty list."
                )
            for idx, item in enumerate(field_val):
                if not isinstance(item, str) or not item.strip():
                    raise KnowledgeBaseValidationError(
                        f"Knowledge file '{source_label}' field '{field}[{idx}]' must be a non-empty string."
                    )

        # Validate summary
        summary = data.get("summary")
        if not isinstance(summary, str) or not summary.strip():
            raise KnowledgeBaseValidationError(
                f"Knowledge file '{source_label}' field 'summary' must be a non-empty string."
            )

    def load_knowledge_base(self, force_reload: bool = False) -> Dict[str, Dict[str, Any]]:
        """Load and cache groundwater recommendation rules from JSON files.

        Parameters
        ----------
        force_reload : bool, default False
            If True, forces reloading from disk even if cache is populated.

        Returns
        -------
        Dict[str, Dict[str, Any]]
            Map of stress_level -> recommendation dict.
        """
        if self._cache is not None and not force_reload:
            return self._cache

        with self._lock:
            if self._cache is not None and not force_reload:
                return self._cache

            target_dir = self.knowledge_directory
            if not target_dir.exists() or not target_dir.is_dir():
                raise MissingKnowledgeFileError(
                    f"Knowledge base directory '{target_dir}' does not exist or is not a directory."
                )

            json_files = list(target_dir.glob("*.json"))
            if not json_files:
                raise MissingKnowledgeFileError(
                    f"No knowledge base JSON files found in directory '{target_dir}'."
                )

            catalog: Dict[str, Dict[str, Any]] = {}

            for json_path in json_files:
                if json_path.name == "district_groups.json":
                    continue  # Handle district groups separately

                try:
                    with open(json_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                except json.JSONDecodeError as exc:
                    raise InvalidKnowledgeFileError(
                        f"Failed to parse JSON file '{json_path.name}': {exc}"
                    ) from exc
                except Exception as exc:
                    raise InvalidKnowledgeFileError(
                        f"Error reading file '{json_path.name}': {exc}"
                    ) from exc

                self.validate_recommendation_dict(data, json_path.name)

                stress_level = data["stress_level"].strip()
                if stress_level in catalog:
                    raise KnowledgeBaseValidationError(
                        f"Duplicate recommendation rule definition for stress_level '{stress_level}' "
                        f"found in '{json_path.name}'."
                    )

                catalog[stress_level] = data

            # Verify all mandatory stress levels are defined
            missing_stress = VALID_STRESS_LEVELS - set(catalog.keys())
            if missing_stress:
                raise KnowledgeBaseValidationError(
                    f"Knowledge base is missing rule definitions for stress levels: {sorted(list(missing_stress))}."
                )

            # Load district groups configuration
            dg_path = target_dir / "district_groups.json"
            if dg_path.exists():
                try:
                    with open(dg_path, "r", encoding="utf-8") as f:
                        self._district_groups_cache = json.load(f)
                except Exception as exc:
                    logger.warning("Error reading district_groups.json: %s", exc)
                    self._district_groups_cache = {}
            else:
                self._district_groups_cache = {}

            self._cache = catalog
            logger.info("Successfully loaded and cached %d recommendation rule definitions.", len(catalog))
            return self._cache

    def get_district_groups(self) -> Dict[str, List[str]]:
        """Return district groups configuration dict."""
        self.load_knowledge_base()
        return self._district_groups_cache or {}

    def get_district_group(self, district_name: Optional[str]) -> Optional[str]:
        """Resolve district group name (e.g., Arid, Semi-Arid) for a district."""
        if not district_name:
            return None

        norm_d = str(district_name).strip().lower()
        groups = self.get_district_groups()

        for group_name, districts in groups.items():
            for d in districts:
                if d.strip().lower() == norm_d:
                    return group_name
        return None

    def get_recommendation_for_stress(self, stress_level: str) -> Dict[str, Any]:
        """Retrieve recommendation dictionary for a given groundwater stress level.

        Parameters
        ----------
        stress_level : str
            Stress level designation (Safe, Semi-Critical, Critical, Over-Exploited).

        Returns
        -------
        Dict[str, Any]
            Validated recommendation dictionary.
        """
        catalog = self.load_knowledge_base()

        # Case-insensitive / whitespace-resilient lookup
        norm_input = str(stress_level).strip().lower()
        for key, rec_dict in catalog.items():
            if key.lower() == norm_input:
                return rec_dict

        raise KnowledgeBaseValidationError(
            f"Groundwater stress level '{stress_level}' is not defined in Knowledge Base."
        )


# Singleton accessor
_loader_instance: Optional[RecommendationLoader] = None


def get_recommendation_loader(knowledge_dir: Optional[Path] = None) -> RecommendationLoader:
    """Return singleton instance of RecommendationLoader."""
    global _loader_instance
    if _loader_instance is None:
        _loader_instance = RecommendationLoader(knowledge_dir=knowledge_dir)
    else:
        _loader_instance._knowledge_dir = knowledge_dir
    return _loader_instance
