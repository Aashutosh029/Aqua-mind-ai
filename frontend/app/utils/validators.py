"""
Validation Utilities for the AquaMind AI Frontend.
Provides functional regular expression checks and numeric boundaries validation.
"""
import re
from typing import Tuple


def validate_email(email: str) -> Tuple[bool, str]:
    """
    Validates email format using regular expressions.
    
    Args:
        email: Email string to check.
        
    Returns:
        Tuple of (is_valid: bool, error_message: str).
    """
    if not email:
        return False, "Email cannot be empty."
        
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    if not re.match(pattern, email.strip()):
        return False, "Please enter a valid email address (e.g. user@example.com)."
        
    return True, ""


def validate_password_strength(password: str) -> Tuple[bool, str]:
    """
    Validates that a password satisfies complexity criteria.
    Requires at least 8 characters, 1 uppercase letter, 1 lowercase letter, and 1 number.
    
    Args:
        password: Password string.
        
    Returns:
        Tuple of (is_valid: bool, error_message: str).
    """
    if not password:
        return False, "Password cannot be empty."
        
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
        
    if not any(char.isupper() for char in password):
        return False, "Password must contain at least one uppercase letter."
        
    if not any(char.islower() for char in password):
        return False, "Password must contain at least one lowercase letter."
        
    if not any(char.isdigit() for char in password):
        return False, "Password must contain at least one number."
        
    return True, ""


def validate_coordinates(latitude: float, longitude: float) -> Tuple[bool, str]:
    """
    Validates that coordinates are within normal geolocational limits.
    Latitude: [-90, 90], Longitude: [-180, 180].
    
    Args:
        latitude: Latitude.
        longitude: Longitude.
        
    Returns:
        Tuple of (is_valid: bool, error_message: str).
    """
    if latitude is None or longitude is None:
        return False, "Coordinates cannot contain empty or null values."
        
    if not -90.0 <= latitude <= 90.0:
        return False, "Latitude must be between -90.0 and 90.0 degrees."
        
    if not -180.0 <= longitude <= 180.0:
        return False, "Longitude must be between -180.0 and 180.0 degrees."
        
    return True, ""
