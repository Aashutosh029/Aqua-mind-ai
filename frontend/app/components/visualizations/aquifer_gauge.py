"""
Aquifer Gauge Reusable Visualization Component for AquaMind AI.
Renders an animated wave tank indicating water table levels and risk status.
"""
import streamlit as st
from typing import Optional
import textwrap
from app.utils.groundwater import normalize_groundwater_category, get_groundwater_color, get_groundwater_badge_style

def calculate_aquifer_pct(depth_meters: float, max_depth: float = 40.0) -> float:
    """
    Helper function to calculate the water fill percentage based on depth.
    Clamps the returned percentage between 0% and 100%.
    """
    if max_depth <= 0:
        return 0.0
    pct = ((max_depth - depth_meters) / max_depth) * 100.0
    return max(0.0, min(100.0, pct))


def classify_aquifer(depth_meters: float) -> str:
    """
    Determines status using AquaMind AI groundwater depth rules.
    """
    return normalize_groundwater_category("", depth_meters)


def get_groundwater_recommendation(status: str) -> str:
    """
    Generates recommendation text based on aquifer condition category.
    """
    cat = normalize_groundwater_category(status)
    if cat == "Healthy":
        return "Groundwater reserves are healthy. Continue sustainable irrigation practices."
    elif cat == "Moderate":
        return "Moderate water table depth. Implement water-saving drip and micro-irrigation."
    elif cat == "Deep":
        return "Deep groundwater level. Reduce extraction and prioritize artificial recharge."
    else:
        return "Very deep water table deficit. Restrict extraction and switch to drought-resistant crops."


def render_aquifer_gauge(depth_meters: Optional[float], status: Optional[str] = None, title: Optional[str] = "Aquifer Depth Level") -> None:
    """
    Renders the aquifer gauge block with current depth and condition readouts.
    If depth_meters is None, displays a friendly unavailable message.
    """
    if depth_meters is None:
        title_html = f'<h4 style="margin: 0 0 var(--spacing-md) 0; font-family: var(--font-display); color: var(--accent-color); font-size: var(--font-size-h3);">💧 {title or "Aquifer Depth Level"}</h4>'
        st.markdown(
            textwrap.dedent(f"""
            <div class="custom-card" style="margin-bottom: var(--spacing-lg); padding: var(--spacing-lg); text-align: center;">
                {title_html}
                <p style="color: var(--text-secondary); font-family: var(--font-sans); margin: 40px 0; font-size: var(--font-size-small);">No groundwater data available</p>
            </div>
            """).replace('\n', ''),
            unsafe_allow_html=True
        )
        return

    # 1. Classify status and recommendation dynamically using central utility
    resolved_category = normalize_groundwater_category(status, depth_meters)
    resolved_recommendation = get_groundwater_recommendation(resolved_category)
    badge_style = get_groundwater_badge_style(resolved_category)
    color = badge_style["color"]

    # 2. Calculate dynamic water tank height percentage
    water_pct = calculate_aquifer_pct(depth_meters)
    
    title_html = ""
    if title:
        title_html = f'<h4 style="margin: 0 0 var(--spacing-md) 0; font-family: var(--font-display); color: var(--accent-color); font-size: var(--font-size-h3);">💧 {title}</h4>'

    gauge_html = textwrap.dedent(f"""
    <div class="custom-card" style="margin-bottom: var(--spacing-lg); padding: var(--spacing-lg); display: flex; flex-direction: column; gap: var(--spacing-md);">
        {title_html}
        
        <div style="display: flex; align-items: center; gap: 32px; flex-wrap: wrap;">
            <!-- Aquifer tank simulation -->
            <div title="Visual representation of the aquifer table." style="position: relative; width: 140px; height: 180px; background-color: rgba(var(--text-primary-rgb), 0.03); border: 2px solid var(--border-color); border-radius: 12px; overflow: hidden; box-shadow: inset 0 4px 8px rgba(0,0,0,0.05), var(--box-shadow-sm);">
                <!-- Depth grid lines -->
                <div style="position: absolute; top: 25%; width: 100%; border-top: 1px dashed rgba(var(--text-primary-rgb), 0.1);"></div>
                <div style="position: absolute; top: 50%; width: 100%; border-top: 1px dashed rgba(var(--text-primary-rgb), 0.1);"></div>
                <div style="position: absolute; top: 75%; width: 100%; border-top: 1px dashed rgba(var(--text-primary-rgb), 0.1);"></div>
                
                <!-- Soil Layer marker representing dry ground -->
                <div style="position: relative; z-index: 10; height: 28px; background: linear-gradient(to bottom, #8B5A2B, #6B4226); border-bottom: 2px solid rgba(0,0,0,0.2); text-align: center; font-size: 10px; color: #FFF; line-height: 28px; font-weight: bold; letter-spacing: 1px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">SURFACE</div>
                
                <!-- Water level box -->
                <div style="position: absolute; bottom: 0; left: 0; width: 100%; height: {water_pct}%; background: linear-gradient(to bottom, {color}, rgba(0,0,0,0.2)); opacity: 0.9; transition: height 1.5s cubic-bezier(0.4, 0, 0.2, 1);">
                    <!-- Animated Wave Overlay -->
                    <div style="position: absolute; top: -8px; left: 0; width: 200%; height: 16px; background-image: radial-gradient(circle at 50% 100%, rgba(255,255,255,0.2) 4px, transparent 5px); background-size: 16px 16px; animation: wave-move 3s linear infinite;"></div>
                </div>
                
                <!-- Floating depth marker -->
                <div style="position: absolute; bottom: calc({water_pct}% - 12px); right: -8px; font-family: var(--font-mono); font-size: 0.8rem; font-weight: 700; color: #FFF; background-color: var(--text-primary); padding: 4px 8px; border-radius: 6px; box-shadow: 0 4px 6px rgba(0,0,0,0.2); z-index: 20;">
                    {depth_meters:.1f}m
                </div>
            </div>
            
            <!-- Observation readout -->
            <div style="flex: 1; min-width: 240px; display: flex; flex-direction: column; gap: 16px;">
                <div>
                    <div style="display: flex; align-items: center; gap: 6px;">
                        <span style="font-size: 0.85rem; color: var(--text-secondary); text-transform: uppercase; font-weight: 600; letter-spacing: 0.5px;">Observed Depth (m bgl)</span>
                        <span title="Physical distance from surface to water table." style="cursor: help; color: var(--accent-color); font-size: 0.9rem;">ⓘ</span>
                    </div>
                    <h2 style="margin: 4px 0 0 0; font-family: var(--font-mono); font-size: 2.2rem; color: var(--text-primary); font-weight: 700; line-height: 1;">{depth_meters:.1f} <span style="font-size: 1.2rem; font-family: var(--font-sans); color: var(--text-secondary);">meters</span></h2>
                </div>
                
                <div>
                    <div style="display: flex; align-items: center; gap: 6px;">
                        <span style="font-size: 0.85rem; color: var(--text-secondary); text-transform: uppercase; font-weight: 600; letter-spacing: 0.5px;">Aquifer Condition</span>
                        <span title="Classification based on AquaMind AI groundwater depth assessment guidelines." style="cursor: help; color: var(--accent-color); font-size: 0.9rem;">ⓘ</span>
                    </div>
                    <div style="margin-top: 8px;">
                        <span style="background-color: {color}; color: #ffffff; padding: 6px 14px; border-radius: 20px; font-size: 0.85rem; font-weight: 700; letter-spacing: 0.5px; box-shadow: 0 2px 4px rgba(0,0,0,0.15);">
                            {resolved_category.upper()}
                        </span>
                    </div>
                </div>
                
                <div style="background-color: rgba(var(--text-primary-rgb), 0.03); padding: 12px 16px; border-radius: 8px; border-left: 4px solid {color}; margin-top: 4px;">
                    <p style="margin: 0px; font-size: 0.9rem; color: var(--text-primary); line-height: 1.5; font-family: var(--font-sans); font-weight: 500;">
                        {resolved_recommendation}
                    </p>
                </div>
            </div>
        </div>
    </div>
    """)
    st.markdown(gauge_html.replace('\n', ''), unsafe_allow_html=True)
