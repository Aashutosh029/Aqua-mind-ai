"""
Design Tokens and Theme Configuration System for AquaMind AI.
Provides design token definitions (colors, spacing, typography) and styles injector using native CSS media queries for OS theme switching.
"""
import os
import streamlit as st
from typing import Dict, Any

# Spacing Design Tokens
SPACING_TOKENS: Dict[str, str] = {
    "xs": "4px",
    "sm": "8px",
    "md": "16px",
    "lg": "24px",
    "xl": "32px",
}

# Typography Design Tokens
TYPOGRAPHY_TOKENS: Dict[str, Dict[str, str]] = {
    "fonts": {
        "display": "'Fraunces', Georgia, serif",
        "sans": "'Inter', system-ui, -apple-system, sans-serif",
        "mono": "'JetBrains Mono', SFMono-Regular, Consolas, monospace"
    },
    "sizes": {
        "title": "32px",
        "subtitle": "20px",
        "h1": "28px",
        "h2": "24px",
        "h3": "20px",
        "body": "16px",
        "small": "14px",
        "xs": "12px"
    },
    "weights": {
        "light": "300",
        "normal": "400",
        "medium": "500",
        "semibold": "600",
        "bold": "700"
    }
}

# Border Radius & Shadows
SHADOW_TOKENS: Dict[str, str] = {
    "sm": "0 2px 4px 0 rgba(0, 0, 0, 0.05)",
    "md": "0 4px 12px 0 rgba(0, 0, 0, 0.08)",
    "lg": "0 8px 30px 0 rgba(0, 0, 0, 0.12)"
}

RADIUS_TOKENS: Dict[str, str] = {
    "sm": "6px",
    "md": "12px",
    "lg": "16px",
    "full": "9999px"
}


def hex_to_rgb(hex_str: str) -> str:
    """Converts hex color code to comma-separated RGB string (e.g. #B5502F -> 181, 80, 47)"""
    hex_str = hex_str.lstrip('#')
    if len(hex_str) == 3:
        hex_str = "".join(c*2 for c in hex_str)
    return f"{int(hex_str[0:2], 16)}, {int(hex_str[2:4], 16)}, {int(hex_str[4:6], 16)}"


def inject_custom_css() -> None:
    """
    Reads the main global CSS file and injects its values dynamically 
    along with CSS custom properties matching current design tokens for automatic Light/Dark mode.
    """
    # Load fonts from Google Fonts and Lucide Icons
    font_import = """
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,100..900;1,9..144,100..900&family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/lucide-static@latest/font/lucide.css">
    """
    st.markdown(font_import, unsafe_allow_html=True)
    
    # Compile tokens into CSS Variables with automatic theme switching
    css_vars = f"""
    <style>
    /* Default (Light Mode: Warm Nature Theme) */
    :root {{
        /* Colors */
        --primary-color: #2E7D32;
        --primary-rgb: {hex_to_rgb("#2E7D32")};
        --primary-hover: #1B5E20;
        --primary-active: #145A32;
        
        --secondary-color: #1B5E20;
        --secondary-rgb: {hex_to_rgb("#1B5E20")};
        
        --background-primary: #F7F0DF;
        --background-primary-rgb: {hex_to_rgb("#F7F0DF")};
        --background-secondary: #FFF9ED;
        
        --card-bg: #FFFCF5;
        --border-color: #E8DCC4;
        --border-rgb: {hex_to_rgb("#E8DCC4")};
        
        --text-primary: #2F2A24;
        --text-primary-rgb: {hex_to_rgb("#2F2A24")};
        --text-secondary: #6B6257;
        --text-secondary-rgb: {hex_to_rgb("#6B6257")};
        
        --color-success: #43A047;
        --color-warning: #D97706;
        --color-error: #DC2626;

        /* Shadows, Radius, Typography, Spacing (Global) */
        --box-shadow-sm: {SHADOW_TOKENS["sm"]};
        --box-shadow-md: {SHADOW_TOKENS["md"]};
        --box-shadow-lg: {SHADOW_TOKENS["lg"]};
        --radius-sm: {RADIUS_TOKENS["sm"]};
        --radius-md: {RADIUS_TOKENS["md"]};
        --radius-lg: {RADIUS_TOKENS["lg"]};
        --radius-full: {RADIUS_TOKENS["full"]};
        
        --font-display: {TYPOGRAPHY_TOKENS["fonts"]["display"]};
        --font-sans: {TYPOGRAPHY_TOKENS["fonts"]["sans"]};
        --font-mono: {TYPOGRAPHY_TOKENS["fonts"]["mono"]};
        
        --font-size-title: {TYPOGRAPHY_TOKENS["sizes"]["title"]};
        --font-size-subtitle: {TYPOGRAPHY_TOKENS["sizes"]["subtitle"]};
        --font-size-h1: {TYPOGRAPHY_TOKENS["sizes"]["h1"]};
        --font-size-h2: {TYPOGRAPHY_TOKENS["sizes"]["h2"]};
        --font-size-h3: {TYPOGRAPHY_TOKENS["sizes"]["h3"]};
        --font-size-body: {TYPOGRAPHY_TOKENS["sizes"]["body"]};
        --font-size-small: {TYPOGRAPHY_TOKENS["sizes"]["small"]};
        --font-size-xs: {TYPOGRAPHY_TOKENS["sizes"]["xs"]};
        
        --spacing-xs: {SPACING_TOKENS["xs"]};
        --spacing-sm: {SPACING_TOKENS["sm"]};
        --spacing-md: {SPACING_TOKENS["md"]};
        --spacing-lg: {SPACING_TOKENS["lg"]};
        --spacing-xl: {SPACING_TOKENS["xl"]};
        
        /* Compat aliases for old code until fully refactored */
        --accent-color: #1B5E20;
        --accent-rgb: {hex_to_rgb("#1B5E20")};
    }}

    /* Dark Mode (Forest Theme) */
    @media (prefers-color-scheme: dark) {{
        :root {{
            --primary-color: #4CAF50;
            --primary-rgb: {hex_to_rgb("#4CAF50")};
            --primary-hover: #43A047;
            --primary-active: #2E7D32;
            
            --secondary-color: #43A047;
            --secondary-rgb: {hex_to_rgb("#43A047")};
            
            --background-primary: #101513;
            --background-primary-rgb: {hex_to_rgb("#101513")};
            --background-secondary: #1A221D;
            
            --card-bg: #243128;
            --border-color: #37463A;
            --border-rgb: {hex_to_rgb("#37463A")};
            
            --text-primary: #F5F5F5;
            --text-primary-rgb: {hex_to_rgb("#F5F5F5")};
            --text-secondary: #B8C2B9;
            --text-secondary-rgb: {hex_to_rgb("#B8C2B9")};
            
            --color-success: #43A047;
            --color-warning: #D97706;
            --color-error: #DC2626;
            
            --accent-color: #43A047;
            --accent-rgb: {hex_to_rgb("#43A047")};
            --box-shadow-sm: 0 2px 4px 0 rgba(0, 0, 0, 0.4);
            --box-shadow-md: 0 4px 12px 0 rgba(0, 0, 0, 0.6);
            --box-shadow-lg: 0 8px 30px 0 rgba(0, 0, 0, 0.8);
        }}
    }}
    
    /* Ensure Streamlit App Background exactly matches the theme */
    .stApp {{
        background-color: var(--background-primary) !important;
    }}
    
    /* Add subtle transitions to interactive elements globally */
    button, input, select, textarea, .stButton > button, div[data-testid="stVerticalBlock"] {{
        transition: all 0.2s ease !important;
    }}
    </style>
    """
    st.markdown(css_vars, unsafe_allow_html=True)

    # Inject global assets/css/main.css rules
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        css_file_path = os.path.join(os.path.dirname(current_dir), "assets", "css", "main.css")
        
        if os.path.exists(css_file_path):
            with open(css_file_path, "r", encoding="utf-8") as f:
                css_content = f.read()
                st.markdown(f"<style>{css_content}</style>", unsafe_allow_html=True)
    except Exception as e:
        pass

