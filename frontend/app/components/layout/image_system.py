"""
Responsive Image System Component for AquaMind AI.
Provides a shared, centralized implementation for rendering scalable images 
without cropping, maintaining exact aspect ratios.
"""
import os
import base64
import streamlit as st
from typing import Optional


def render_responsive_image(
    image_filename: str,
    alt_text: str = "",
    height_px: Optional[int] = None,
    object_fit: str = "contain",
    css_classes: str = "responsive-image-container",
    margin_bottom: str = "24px"
) -> None:
    """
    Safely renders a responsive base64 image preventing clipping and overflow.
    
    Args:
        image_filename: File name (assumed to be in assets/images/)
        alt_text: Screen reader text.
        height_px: Fixed height container (if None, scales natively).
        object_fit: "contain" to preserve whole image, "cover" to fill shape.
        css_classes: Any additional wrapper CSS classes.
        margin_bottom: Margin adjustment.
    """
    img_b64 = ""
    try:
        # Resolve to assets/images
        current_dir = os.path.dirname(os.path.abspath(__file__))
        app_dir = os.path.dirname(os.path.dirname(current_dir))
        image_path = os.path.join(app_dir, "assets", "images", image_filename)
        
        if os.path.exists(image_path):
            with open(image_path, "rb") as f:
                img_b64 = base64.b64encode(f.read()).decode()
    except Exception:
        pass

    if img_b64:
        height_style = f"height: {height_px}px;" if height_px else "height: 100%; min-height: 200px;"
        
        html = f"""
        <div class="{css_classes}" style="
            width: 100%; 
            {height_style}
            margin-bottom: {margin_bottom};
            border-radius: var(--radius-lg);
            overflow: hidden;
            display: flex;
            align-items: center;
            justify-content: center;
            background-color: rgba(var(--background-primary-rgb), 0.02);
            border: 1px solid rgba(var(--border-rgb), 0.15);
        ">
            <img src="data:image/png;base64,{img_b64}" alt="{alt_text}" style="
                width: 100%;
                height: 100%;
                object-fit: {object_fit};
                border-radius: var(--radius-lg);
            "/>
        </div>
        """
        st.markdown(html, unsafe_allow_html=True)
    else:
        # Fallback empty state
        st.markdown(
            f"<div style='width: 100%; height: {height_px or 200}px; border-radius: var(--radius-lg); border: 1px dashed var(--border-color); display: flex; align-items: center; justify-content: center; color: var(--text-secondary); margin-bottom: {margin_bottom};'>"
            f"<span>Image not found</span>"
            f"</div>",
            unsafe_allow_html=True
        )
