"""
Common button widgets for AquaMind AI.
Provides reusable button renderings with custom styling hooks.
"""
import streamlit as st
from typing import Callable, Optional

def render_primary_button(label: str, on_click: Optional[Callable[[], None]] = None, key: Optional[str] = None) -> bool:
    """
    Renders a standard primary action button with AquaMind brand colors.
    
    Args:
        label: Text displayed on the button.
        on_click: Callback action executed when pressed.
        key: Streamlit unique component identifier key.
        
    Returns:
        True if clicked, False otherwise.
    """
    return st.button(label, on_click=on_click, key=key, type="primary", use_container_width=True)


def render_secondary_button(label: str, on_click: Optional[Callable[[], None]] = None, key: Optional[str] = None) -> bool:
    """
    Renders an outline/secondary action button.
    
    Args:
        label: Text displayed on the button.
        on_click: Callback action executed when pressed.
        key: Streamlit unique component identifier key.
        
    Returns:
        True if clicked, False otherwise.
    """
    return st.button(label, on_click=on_click, key=key, type="secondary", use_container_width=True)
