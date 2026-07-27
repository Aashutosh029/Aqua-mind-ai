"""
Responsive Image System & Intelligent Banner Layout Component for AquaMind AI.
Provides reusable hero banner layouts (Layout A, Layout B, Layout C) that adapt to artwork composition
without cropping or distortion, maintaining exact aspect ratios.
"""
import os
import base64
import streamlit as st
from typing import List, Optional


def get_image_b64(image_filename: str) -> str:
    """
    Resolves image path and encodes binary file into base64 string.
    Supports legacy mapping to approved production banner assets.
    """
    legacy_map = {
        "landing_hero.png": "landing page.png",
        "landing_hero": "landing page.png",
        "weather_climate_telemetry.png": "weather.png",
        "groundwater_aquifer_layer.png": "groundwater.png",
        "farmer_crop_ai.png": "crop_recommendation.png",
        "rajasthan_irrigation_hero.png": "dashboard.png",
        "Dashboard.png": "dashboard.png",
        "Weather.png": "weather.png",
        "Ground water.png": "groundwater.png",
        "Map.png": "map.png",
        "Crop recommendation.png": "crop_recommendation.png",
        "AI explanation.png": "ai_explanation.png",
        "Final report.png": "final_report.png"
    }
    
    target_filename = legacy_map.get(image_filename, image_filename)
    current_dir = os.path.dirname(os.path.abspath(__file__))
    app_dir = os.path.dirname(os.path.dirname(current_dir))
    
    possible_paths = [
        os.path.join(app_dir, "assets", "images", "banner", target_filename),
        os.path.join(app_dir, "assets", "images", target_filename),
        os.path.join(app_dir, "assets", "images", image_filename),
        os.path.join(app_dir, "assets", "images", "banner", image_filename),
    ]
    
    for p in possible_paths:
        if os.path.exists(p):
            try:
                with open(p, "rb") as f:
                    return base64.b64encode(f.read()).decode()
            except Exception:
                pass
    return ""


def render_split_hero_section(
    image_filename: str,
    title: str,
    subtitle: Optional[str] = None,
    breadcrumbs: Optional[List[str]] = None,
    badge_text: Optional[str] = None,
    alt_text: str = "",
    image_width_ratio: float = 0.46,
    max_height_px: int = 250,
    margin_bottom: str = "24px"
) -> None:
    """
    Reusable Split-Layout Component (Left: Image Banner Illustration 45–50% width, Right: Content)
    Used across: Dashboard, Weather Analytics, Groundwater Analytics, Interactive Map, Crop Recommendation.
    """
    # 1. Render Breadcrumbs if provided
    if breadcrumbs:
        crumb_text = " / ".join(crumb for crumb in breadcrumbs)
        st.markdown(
            f"<div style='font-size: 0.85rem; margin-bottom: 12px; color: var(--text-secondary); font-family: var(--font-sans); font-weight: 500; letter-spacing: 0.5px;'>"
            f"📍 {crumb_text.upper()}"
            f"</div>",
            unsafe_allow_html=True
        )

    # 2. Split layout columns (Left: Banner Illustration, Right: Primary Content)
    left_ratio = float(image_width_ratio)
    right_ratio = float(1.0 - image_width_ratio)
    col_img, col_content = st.columns([left_ratio, right_ratio], gap="medium")

    with col_img:
        img_b64 = get_image_b64(image_filename)
        if img_b64:
            html = f"""
            <div class="split-hero-image-card" style="
                width: 100%;
                height: {max_height_px}px;
                max-height: {max_height_px}px;
                border-radius: var(--radius-lg, 12px);
                overflow: hidden;
                display: flex;
                align-items: center;
                justify-content: center;
                background-color: var(--card-bg, rgba(30, 41, 59, 0.5));
                border: 1px solid var(--border-color);
                box-shadow: var(--box-shadow-md);
            ">
                <img src="data:image/png;base64,{img_b64}" alt="{alt_text or title}" style="
                    width: 100%;
                    height: 100%;
                    object-fit: contain;
                    object-position: center;
                    border-radius: var(--radius-lg, 12px);
                    display: block;
                "/>
            </div>
            """
            st.markdown(html, unsafe_allow_html=True)
        else:
            st.markdown(
                f"<div style='width: 100%; height: {max_height_px}px; border-radius: var(--radius-lg, 12px); border: 1px dashed var(--border-color); display: flex; align-items: center; justify-content: center; color: var(--text-secondary);'>"
                f"<span>Banner image not found: {image_filename}</span></div>",
                unsafe_allow_html=True
            )

    with col_content:
        badge_html = ""
        if badge_text:
            badge_html = (
                f"<span class='status-badge mb-xs' style='background-color: rgba(var(--primary-rgb, 16, 185, 129), 0.12); "
                f"color: var(--primary-color, #10b981); border: 1px solid rgba(var(--primary-rgb, 16, 185, 129), 0.3); "
                f"padding: 4px 12px; border-radius: 9999px; font-size: 0.78rem; font-weight: 700; display: inline-block; margin-bottom: 10px;'>"
                f"{badge_text}</span>"
            )
        
        sub_html = f"<p style='color: var(--text-secondary); font-size: 1.05rem; margin-top: 8px; line-height: 1.6; margin-bottom: 0px;'>{subtitle}</p>" if subtitle else ""
        
        st.markdown(
            f"<div style='display: flex; flex-direction: column; justify-content: center; height: 100%; padding-left: 4px;'>\n"
            f"  {badge_html}\n"
            f"  <h1 style='margin-bottom: 0px; font-family: var(--font-display); font-size: 2.1rem; line-height: 1.25; color: var(--text-primary);'>{title}</h1>\n"
            f"  {sub_html}\n"
            f"</div>",
            unsafe_allow_html=True
        )

    st.markdown(f"<div style='margin-bottom: {margin_bottom};'></div>", unsafe_allow_html=True)


def render_responsive_image(
    image_filename: str,
    alt_text: str = "",
    height_px: Optional[int] = None,
    object_fit: str = "contain",
    object_position: str = "center",
    css_classes: str = "responsive-image-container",
    margin_bottom: str = "24px"
) -> None:
    """
    Base image renderer displaying feature artwork cleanly without cropping.
    """
    img_b64 = get_image_b64(image_filename)
    if img_b64:
        h_px = height_px or 280
        html = f"""
        <div class="{css_classes}" style="
            width: 100%; 
            height: {h_px}px;
            max-height: {h_px}px;
            margin-bottom: {margin_bottom};
            border-radius: var(--radius-lg, 12px);
            overflow: hidden;
            display: flex;
            align-items: center;
            justify-content: center;
            background-color: var(--card-bg, rgba(30, 41, 59, 0.5));
            border: 1px solid var(--border-color);
            box-shadow: var(--box-shadow-md);
        ">
            <img src="data:image/png;base64,{img_b64}" alt="{alt_text}" style="
                width: 100%;
                height: 100%;
                object-fit: {object_fit};
                object-position: {object_position};
                border-radius: var(--radius-lg, 12px);
                display: block;
            "/>
        </div>
        """
        st.markdown(html, unsafe_allow_html=True)
    else:
        st.markdown(
            f"<div style='width: 100%; height: {height_px or 200}px; border-radius: var(--radius-lg, 12px); border: 1px dashed var(--border-color); display: flex; align-items: center; justify-content: center; color: var(--text-secondary); margin-bottom: {margin_bottom};'>"
            f"<span>Image not found: {image_filename}</span></div>",
            unsafe_allow_html=True
        )


def render_hero_banner_full(
    image_filename: str,
    alt_text: str = "",
    max_height_px: int = 300,
    margin_bottom: str = "24px",
    object_fit: str = "contain",
    object_position: str = "bottom center"
) -> None:
    """
    LAYOUT A — Full Width Hero Banner
    Full width presentation revealing complete artwork and bottom text/branding.
    Used for: Dashboard, Weather Analytics.
    """
    img_b64 = get_image_b64(image_filename)
    if img_b64:
        html = f"""
        <div class="hero-banner-full-container" style="
            width: 100%;
            height: {max_height_px}px;
            max-height: {max_height_px}px;
            margin-bottom: {margin_bottom};
            border-radius: var(--radius-lg, 12px);
            overflow: hidden;
            display: flex;
            align-items: center;
            justify-content: center;
            background-color: var(--card-bg, rgba(30, 41, 59, 0.5));
            border: 1px solid var(--border-color);
            box-shadow: var(--box-shadow-md);
        ">
            <img src="data:image/png;base64,{img_b64}" alt="{alt_text}" style="
                width: 100%;
                height: 100%;
                object-fit: {object_fit};
                object-position: {object_position};
                border-radius: var(--radius-lg, 12px);
                display: block;
            "/>
        </div>
        """
        st.markdown(html, unsafe_allow_html=True)
    else:
        render_responsive_image(image_filename, alt_text, max_height_px, margin_bottom=margin_bottom)


def render_hero_banner_right(
    image_filename: str,
    title: str,
    subtitle: Optional[str] = None,
    breadcrumbs: Optional[List[str]] = None,
    alt_text: str = "",
    max_height_px: int = 240,
    margin_bottom: str = "24px",
    object_fit: str = "contain",
    object_position: str = "center"
) -> None:
    """
    LAYOUT B — Right-Aligned Hero Card
    Combines left-aligned heading/description with a right-aligned illustration showing complete artwork.
    Used for: Groundwater Analytics, Crop Recommendation.
    """
    render_split_hero_section(
        image_filename=image_filename,
        title=title,
        subtitle=subtitle,
        breadcrumbs=breadcrumbs,
        alt_text=alt_text,
        max_height_px=max_height_px,
        margin_bottom=margin_bottom,
        image_width_ratio=0.46
    )


def render_hero_banner_center(
    image_filename: str,
    alt_text: str = "",
    max_width_px: int = 860,
    max_height_px: int = 280,
    margin_bottom: str = "24px",
    object_fit: str = "contain",
    object_position: str = "center"
) -> None:
    """
    LAYOUT C — Center Feature Card
    Banner centered horizontally displaying complete artwork (e.g. Rajasthan map top-to-bottom).
    Used for: Interactive Map.
    """
    img_b64 = get_image_b64(image_filename)
    if img_b64:
        html = f"""
        <div style="display: flex; justify-content: center; width: 100%; margin-bottom: {margin_bottom};">
            <div class="hero-banner-center-card" style="
                width: 100%;
                max-width: {max_width_px}px;
                height: {max_height_px}px;
                max-height: {max_height_px}px;
                border-radius: var(--radius-lg, 12px);
                overflow: hidden;
                display: flex;
                align-items: center;
                justify-content: center;
                background-color: var(--card-bg, rgba(30, 41, 59, 0.5));
                border: 1px solid var(--border-color);
                box-shadow: var(--box-shadow-md);
            ">
                <img src="data:image/png;base64,{img_b64}" alt="{alt_text}" style="
                    width: 100%;
                    height: 100%;
                    object-fit: {object_fit};
                    object-position: {object_position};
                    border-radius: var(--radius-lg, 12px);
                    display: block;
                "/>
            </div>
        </div>
        """
        st.markdown(html, unsafe_allow_html=True)
    else:
        render_responsive_image(image_filename, alt_text, max_height_px, margin_bottom=margin_bottom)
