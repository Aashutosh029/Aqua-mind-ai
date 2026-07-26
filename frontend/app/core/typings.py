"""
Shared Type Aliases for AquaMind AI Frontend.
Maintains consistent type declarations to avoid duplicate hints across modules.
"""
from typing import Dict, Any, Union, List, TypeVar

# Basic Primitive Aliases
UserId = int
DistrictId = int
CropId = int
Timestamp = str  # ISO 8601 formatted datetime string

# Data Structure Aliases
JsonDict = Dict[str, Any]
JsonList = List[JsonDict]

# HTTP/API Transport Aliases
ApiResponseData = Union[Dict[str, Any], List[Any], str, None]

# Generic Type Variables
T = TypeVar('T')
