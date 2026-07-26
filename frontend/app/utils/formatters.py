"""
Formatters Utility Module for AquaMind AI.
Provides helper methods for displaying measurements, percentages, values, and text blocks cleanly.
"""
from typing import Union


def format_percentage(value: Union[float, int]) -> str:
    """
    Formats a decimal or whole numeric percentage value to text representation.
    e.g. 0.8543 -> '85.4%' or 85 -> '85.0%'
    
    Args:
        value: Numeric percentage value.
        
    Returns:
        str: Formatted percentage string.
    """
    if value is None:
        return "N/A"
    
    # If the value is a fraction (e.g., between -1 and 1) and not exactly 0
    if -1.0 <= value <= 1.0 and value != 0:
        pct = value * 100
    else:
        pct = float(value)
        
    return f"{pct:.1f}%"


def format_groundwater_level(level_meters: float) -> str:
    """
    Formats groundwater depth readings in meters.
    e.g. 12.456 -> '12.46 m'
    
    Args:
        level_meters: Groundwater depth reading.
        
    Returns:
        str: Formatted value with units.
    """
    if level_meters is None:
        return "N/A"
    return f"{level_meters:.2f} m"


def format_temperature(temp_celsius: float) -> str:
    """
    Formats temperature measurements with degrees Celsius unit.
    e.g. 23.4 -> '23.4 °C'
    
    Args:
        temp_celsius: Temperature value.
        
    Returns:
        str: Formatted temperature string.
    """
    if temp_celsius is None:
        return "N/A"
    return f"{temp_celsius:.1f} °C"


def format_coordinates(lat: float, lon: float) -> str:
    """
    Formats coordinate values as a clean string.
    e.g. lat=26.9124, lon=75.7873 -> '26.912° N, 75.787° E'
    
    Args:
        lat: Latitude value.
        lon: Longitude value.
        
    Returns:
        str: Formatted coordinates string.
    """
    if lat is None or lon is None:
        return "N/A"
    
    lat_dir = "N" if lat >= 0 else "S"
    lon_dir = "E" if lon >= 0 else "W"
    
    return f"{abs(lat):.3f}° {lat_dir}, {abs(lon):.3f}° {lon_dir}"
