"""
Weather Loading Skeletons for AquaMind AI.
"""
import streamlit as st

def render_weather_skeleton_metrics() -> None:
    """Renders a skeleton block for weather metrics row."""
    st.markdown(
        f"<div class='skeleton skeleton-card' style='padding: 24px; display: flex; gap: 16px;'>"
        f"<div style='flex: 1;'><div class='skeleton skeleton-text title' style='width: 80%; height: 24px; margin-bottom: 12px;'></div><div class='skeleton skeleton-text body' style='width: 100%; height: 16px;'></div></div>"
        f"<div style='flex: 1;'><div class='skeleton skeleton-text title' style='width: 80%; height: 24px; margin-bottom: 12px;'></div><div class='skeleton skeleton-text body' style='width: 100%; height: 16px;'></div></div>"
        f"<div style='flex: 1;'><div class='skeleton skeleton-text title' style='width: 80%; height: 24px; margin-bottom: 12px;'></div><div class='skeleton skeleton-text body' style='width: 100%; height: 16px;'></div></div>"
        f"<div style='flex: 1;'><div class='skeleton skeleton-text title' style='width: 80%; height: 24px; margin-bottom: 12px;'></div><div class='skeleton skeleton-text body' style='width: 100%; height: 16px;'></div></div>"
        f"</div>",
        unsafe_allow_html=True
    )

def render_weather_skeleton_card() -> None:
    """Renders a skeleton block for a weather card."""
    st.markdown(
        f"<div class='skeleton skeleton-card' style='padding: 24px;'>"
        f"<div class='skeleton skeleton-text title' style='width: 40%; height: 24px; margin-bottom: 16px;'></div>"
        f"<div style='display: flex; gap: 16px; align-items: center; margin-bottom: 16px;'>"
        f"<div class='skeleton' style='width: 50px; height: 50px; border-radius: 50%;'></div>"
        f"<div style='flex: 1;'><div class='skeleton skeleton-text body' style='width: 60%; height: 20px;'></div></div>"
        f"</div>"
        f"<div class='skeleton skeleton-text body' style='width: 100%; height: 14px; margin-bottom: 8px;'></div>"
        f"<div class='skeleton skeleton-text body' style='width: 90%; height: 14px;'></div>"
        f"</div>",
        unsafe_allow_html=True
    )
