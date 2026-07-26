"""
Loader and Spinner context managers for AquaMind AI Frontend.
Ensures unified visual loading states during asynchronous queries.
"""
import streamlit as st
from contextlib import contextmanager
from typing import Generator


@contextmanager
def render_loading_spinner(message: str = "Requesting data from backend...") -> Generator[None, None, None]:
    """
    Renders a unified visual loading state indicator for long-running processes.
    
    Args:
        message: Descriptive string shown next to the spinner.
        
    Yields:
        Control context.
    """
    with st.spinner(message):
        yield
