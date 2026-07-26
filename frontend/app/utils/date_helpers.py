"""
Date and Time Helper Utilities for AquaMind AI.
Provides simple interfaces for calculations and rendering of dates and timestamps.
"""
from datetime import datetime, date
from typing import Union


def format_date_to_string(dt: Union[datetime, date], fmt: str = "%Y-%m-%d") -> str:
    """
    Safely converts a datetime or date object into a formatted string.
    
    Args:
        dt: The date or datetime object.
        fmt: Target format string.
        
    Returns:
        str: Formatted string representation.
    """
    if dt is None:
        return "N/A"
    return dt.strftime(fmt)


def calculate_days_difference(start_date: Union[date, datetime], end_date: Union[date, datetime]) -> int:
    """
    Computes absolute difference in days between two date objects.
    
    Args:
        start_date: Start date.
        end_date: End date.
        
    Returns:
        int: Number of days difference.
    """
    if isinstance(start_date, datetime):
        start_date = start_date.date()
    if isinstance(end_date, datetime):
        end_date = end_date.date()
        
    delta = end_date - start_date
    return abs(delta.days)


def get_relative_time_string(dt: datetime) -> str:
    """
    Converts a datetime into a relative human-readable timestamp (e.g. '3 hours ago').
    
    Args:
        dt: The past datetime object.
        
    Returns:
        str: Relative timestamp string.
    """
    if dt is None:
        return "N/A"
        
    now = datetime.now()
    delta = now - dt
    
    seconds = delta.total_seconds()
    if seconds < 0:
        return "in the future"
        
    if seconds < 60:
        return "just now"
    
    minutes = seconds / 60
    if minutes < 60:
        val = int(minutes)
        return f"{val} minute{'s' if val > 1 else ''} ago"
        
    hours = minutes / 60
    if hours < 24:
        val = int(hours)
        return f"{val} hour{'s' if val > 1 else ''} ago"
        
    days = hours / 24
    if days < 30:
        val = int(days)
        return f"{val} day{'s' if val > 1 else ''} ago"
        
    months = days / 30
    val = int(months)
    return f"{val} month{'s' if val > 1 else ''} ago"
