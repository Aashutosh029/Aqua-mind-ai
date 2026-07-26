import streamlit as st
import textwrap

def render_map_error(message: str = "Unable to load map data.") -> None:
    st.markdown(
        textwrap.dedent(f"""
        <div class="custom-card" style="text-align: center; padding: 40px;">
            <h3 style="color: var(--primary-color);"><i class="lucide lucide-map-pin-off"></i> Map Unavailable</h3>
            <p style="color: var(--text-secondary);">{message}</p>
        </div>
        """),
        unsafe_allow_html=True
    )

def render_map_empty() -> None:
    st.markdown(
        textwrap.dedent(f"""
        <div class="custom-card" style="text-align: center; padding: 40px;">
            <h3 style="color: var(--secondary-color);"><i class="lucide lucide-map"></i> No Map Data</h3>
            <p style="color: var(--text-secondary);">No geographic data is available at this time.</p>
        </div>
        """),
        unsafe_allow_html=True
    )
