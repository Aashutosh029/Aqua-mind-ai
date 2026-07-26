"""
Visual Skeleton Placeholders for Loading States in AquaMind AI.
Renders shimmery mock card blocks, chart layouts, and hero cards.
"""
import streamlit as st


def render_skeleton_hero() -> None:
    """Renders a shimmery skeleton overlay for the main welcome hero."""
    st.markdown(
        f"<div class='skeleton skeleton-hero' style='display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; padding: 40px;'>"
        f"<div class='skeleton skeleton-text title' style='width: 50%; height: 32px;'></div>"
        f"<div class='skeleton skeleton-text body' style='width: 70%; height: 16px;'></div>"
        f"</div>",
        unsafe_allow_html=True
    )


def render_skeleton_card() -> None:
    """Renders a shimmery card skeleton container."""
    st.markdown(
        f"<div class='skeleton skeleton-card' style='padding: 24px;'>"
        f"<div class='skeleton skeleton-text title' style='width: 30%; height: 20px;'></div>"
        f"<div class='skeleton skeleton-text body' style='width: 85%; height: 14px; margin-top: 16px;'></div>"
        f"<div class='skeleton skeleton-text body short' style='width: 60%; height: 14px;'></div>"
        f"</div>",
        unsafe_allow_html=True
    )


def render_skeleton_chart() -> None:
    """Renders a shimmery layout representing loading data trend charts."""
    st.markdown(
        f"<div class='skeleton skeleton-chart' style='padding: 24px; display: flex; flex-direction: column; justify-content: flex-end;'>"
        f"<div style='display: flex; justify-content: space-between; align-items: flex-end; height: 100%; width: 100%; gap: 12px;'>"
        f"<div class='skeleton' style='width: 14%; height: 20%; border-radius: 4px;'></div>"
        f"<div class='skeleton' style='width: 14%; height: 45%; border-radius: 4px;'></div>"
        f"<div class='skeleton' style='width: 14%; height: 75%; border-radius: 4px;'></div>"
        f"<div class='skeleton' style='width: 14%; height: 50%; border-radius: 4px;'></div>"
        f"<div class='skeleton' style='width: 14%; height: 65%; border-radius: 4px;'></div>"
        f"<div class='skeleton' style='width: 14%; height: 90%; border-radius: 4px;'></div>"
        f"</div>"
        f"</div>",
        unsafe_allow_html=True
    )
