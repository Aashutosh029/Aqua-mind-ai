"""
Common input widgets for AquaMind AI.
Provides reusable forms input elements such as text fields and dropdown selects.
"""
import streamlit as st
from typing import Any, List, Optional

def render_text_input(label: str, placeholder: str = "", key: Optional[str] = None) -> str:
    """
    Renders a standard text input field with validator hooks.
    
    Args:
        label: Input title header.
        placeholder: Helper prompt inside the input box.
        key: Streamlit unique component identifier key.
        
    Returns:
        The string typed by the user.
    """
    return st.text_input(label, placeholder=placeholder, key=key)


def render_dropdown(label: str, options: List[Any], default_index: int = 0, key: Optional[str] = None) -> Any:
    """
    Renders a dropdown select component.
    
    Args:
        label: Dropdown title.
        options: Choices list.
        default_index: Standard selected item index.
        key: Streamlit unique component identifier key.
        
    Returns:
        The selected element from options.
    """
    return st.selectbox(label, options, index=default_index, key=key)
