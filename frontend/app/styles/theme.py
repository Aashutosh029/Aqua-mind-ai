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
    "sm": "0 2px 4px 0 rgba(120, 100, 60, 0.08)",
    "md": "0 4px 12px 0 rgba(120, 100, 60, 0.12)",
    "lg": "0 8px 30px 0 rgba(120, 100, 60, 0.16)"
}

RADIUS_TOKENS: Dict[str, str] = {
    "sm": "6px",
    "md": "12px",
    "lg": "16px",
    "full": "9999px"
}


def hex_to_rgb(hex_str: str) -> str:
    """Converts hex color code to comma-separated RGB string (e.g. #2E7D5B -> 46, 125, 91)"""
    hex_str = hex_str.lstrip('#')
    if len(hex_str) == 3:
        hex_str = "".join(c*2 for c in hex_str)
    return f"{int(hex_str[0:2], 16)}, {int(hex_str[2:4], 16)}, {int(hex_str[4:6], 16)}"


def inject_custom_css() -> None:
    """
    Reads the main global CSS file and injects its values dynamically 
    along with CSS custom properties matching current design tokens for automatic Light/Dark mode.
    """
    # Load fonts from Google Fonts, Lucide Icons, and OS Theme Meta
    font_import = """
    <meta name="color-scheme" content="light dark">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,100..900;1,9..144,100..900&family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/lucide-static@latest/font/lucide.css">
    """
    st.markdown(font_import, unsafe_allow_html=True)
    
    # Compile tokens into CSS Variables with automatic OS theme switching
    css_vars = f"""
    <style>
    /* Centralized Brand & Design Tokens (Source of Truth) */
    :root {{
        /* Brand / Accent Tokens */
        --color-brand-green: #2E7D5B;
        --color-brand-green-hover: #256B4D;
        --color-brand-green-pressed: #1E5A40;
        --color-brand-green-soft: #A8CDBB;
        --color-brand-gold: #C9A24B;

        /* Light Mode Design Tokens (Warm Sand Palette) */
        --color-bg-page: #F5EFE2;
        --color-surface-card: #FFFDF9;
        --color-surface-nav: #FFFFFF;
        --color-border: #E3D9C4;
        --color-border-strong: #D0C3A5;
        --color-text-primary: #2B2620;
        --color-text-secondary: #5E564A;
        --color-text-muted: #8A8072;
        --color-icon-default: #4A4438;
        --color-shadow: rgba(120, 100, 60, 0.12);

        /* Light Mode Semantic Colors */
        --color-success: #2E7D5B;
        --color-warning: #B8862E;
        --color-error: #B3453B;
        --color-info: #3B7A9E;

        /* Legacy Mapped Tokens for Theme System */
        --primary-color: #2E7D5B;
        --primary-rgb: {hex_to_rgb("#2E7D5B")};
        --primary-hover: #256B4D;
        --primary-active: #1E5A40;
        
        --secondary-color: #C9A24B;
        --secondary-rgb: {hex_to_rgb("#C9A24B")};
        
        --background-primary: #F5EFE2;
        --background-primary-rgb: {hex_to_rgb("#F5EFE2")};
        --background-secondary: #EFE8DA;
        
        --card-bg: #FFFDF9;
        --border-color: #E3D9C4;
        --border-rgb: {hex_to_rgb("#E3D9C4")};
        
        --text-primary: #2B2620;
        --text-primary-rgb: {hex_to_rgb("#2B2620")};
        --text-secondary: #5E564A;
        --text-secondary-rgb: {hex_to_rgb("#5E564A")};
        --text-muted: #8A8072;
        --text-muted-rgb: {hex_to_rgb("#8A8072")};
        --text-accent: #2E7D5B;
        --text-success: #2E7D5B;
        --text-warning: #B8862E;
        --text-error: #B3453B;

        --accent-color: #2E7D5B;
        --accent-rgb: {hex_to_rgb("#2E7D5B")};

        /* Shadows, Radius, Typography, Spacing (Global) */
        --box-shadow-sm: 0 2px 4px 0 rgba(120, 100, 60, 0.08);
        --box-shadow-md: 0 4px 12px 0 rgba(120, 100, 60, 0.12);
        --box-shadow-lg: 0 8px 30px 0 rgba(120, 100, 60, 0.16);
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
    }}

    .stApp[data-theme="light"] {{
        --color-bg-page: #F5EFE2;
        --color-surface-card: #FFFDF9;
        --color-surface-nav: #FFFFFF;
        --color-border: #E3D9C4;
        --color-border-strong: #D0C3A5;
        --color-text-primary: #2B2620;
        --color-text-secondary: #5E564A;
        --color-text-muted: #8A8072;
        --color-icon-default: #4A4438;
        --color-shadow: rgba(120, 100, 60, 0.12);

        --color-success: #2E7D5B;
        --color-warning: #B8862E;
        --color-error: #B3453B;
        --color-info: #3B7A9E;

        --primary-color: #2E7D5B;
        --primary-rgb: {hex_to_rgb("#2E7D5B")};
        --primary-hover: #256B4D;
        --primary-active: #1E5A40;
        
        --secondary-color: #C9A24B;
        --secondary-rgb: {hex_to_rgb("#C9A24B")};
        
        --background-primary: #F5EFE2;
        --background-primary-rgb: {hex_to_rgb("#F5EFE2")};
        --background-secondary: #EFE8DA;
        
        --card-bg: #FFFDF9;
        --border-color: #E3D9C4;
        --border-rgb: {hex_to_rgb("#E3D9C4")};
        
        --text-primary: #2B2620;
        --text-primary-rgb: {hex_to_rgb("#2B2620")};
        --text-secondary: #5E564A;
        --text-secondary-rgb: {hex_to_rgb("#5E564A")};
        --text-muted: #8A8072;
        --text-muted-rgb: {hex_to_rgb("#8A8072")};
        --text-accent: #2E7D5B;
        --text-success: #2E7D5B;
        --text-warning: #B8862E;
        --text-error: #B3453B;

        --accent-color: #2E7D5B;
        --accent-rgb: {hex_to_rgb("#2E7D5B")};
    }}

    /* Centralized Dark Theme Tokens System */
    @media (prefers-color-scheme: dark) {{
        :root {{
            --color-bg-page: #12181A;
            --color-surface-card: #1B2326;
            --color-surface-nav: #182022;
            --color-border: #2A3336;
            --color-border-strong: #3E4A4E;
            --color-text-primary: #F2F0EA;
            --color-text-secondary: #B8BCB8;
            --color-text-muted: #8A908E;
            --color-icon-default: #E8E6E0;
            --color-shadow: rgba(0, 0, 0, 0.4);

            --color-success: #4CAF87;
            --color-warning: #D9A44E;
            --color-error: #E06B5F;
            --color-info: #5FA3C7;

            --primary-color: #4CAF87;
            --primary-rgb: {hex_to_rgb("#4CAF87")};
            --primary-hover: #389570;
            --primary-active: #2E7D5B;
            
            --secondary-color: #D9A44E;
            --secondary-rgb: {hex_to_rgb("#D9A44E")};
            
            --background-primary: #12181A;
            --background-primary-rgb: {hex_to_rgb("#12181A")};
            --background-secondary: #1B2326;
            
            --card-bg: #1B2326;
            --border-color: #2A3336;
            --border-rgb: {hex_to_rgb("#2A3336")};
            
            --text-primary: #F2F0EA;
            --text-primary-rgb: {hex_to_rgb("#F2F0EA")};
            --text-secondary: #B8BCB8;
            --text-secondary-rgb: {hex_to_rgb("#B8BCB8")};
            --text-muted: #8A908E;
            --text-muted-rgb: {hex_to_rgb("#8A908E")};
            --text-accent: #4CAF87;
            --text-success: #4CAF87;
            --text-warning: #D9A44E;
            --text-error: #E06B5F;
            
            --accent-color: #4CAF87;
            --accent-rgb: {hex_to_rgb("#4CAF87")};
            --box-shadow-sm: 0 2px 4px 0 rgba(0, 0, 0, 0.4);
            --box-shadow-md: 0 4px 12px 0 rgba(0, 0, 0, 0.6);
            --box-shadow-lg: 0 8px 30px 0 rgba(0, 0, 0, 0.8);
        }}
    }}

    .stApp[data-theme="dark"] {{
        --color-bg-page: #12181A;
        --color-surface-card: #1B2326;
        --color-surface-nav: #182022;
        --color-border: #2A3336;
        --color-border-strong: #3E4A4E;
        --color-text-primary: #F2F0EA;
        --color-text-secondary: #B8BCB8;
        --color-text-muted: #8A908E;
        --color-icon-default: #E8E6E0;
        --color-shadow: rgba(0, 0, 0, 0.4);

        --color-success: #4CAF87;
        --color-warning: #D9A44E;
        --color-error: #E06B5F;
        --color-info: #5FA3C7;

        --primary-color: #4CAF87;
        --primary-rgb: {hex_to_rgb("#4CAF87")};
        --primary-hover: #389570;
        --primary-active: #2E7D5B;
        
        --secondary-color: #D9A44E;
        --secondary-rgb: {hex_to_rgb("#D9A44E")};
        
        --background-primary: #12181A;
        --background-primary-rgb: {hex_to_rgb("#12181A")};
        --background-secondary: #1B2326;
        
        --card-bg: #1B2326;
        --border-color: #2A3336;
        --border-rgb: {hex_to_rgb("#2A3336")};
        
        --text-primary: #F2F0EA;
        --text-primary-rgb: {hex_to_rgb("#F2F0EA")};
        --text-secondary: #B8BCB8;
        --text-secondary-rgb: {hex_to_rgb("#B8BCB8")};
        --text-muted: #8A908E;
        --text-muted-rgb: {hex_to_rgb("#8A908E")};
        --text-accent: #4CAF87;
        --text-success: #4CAF87;
        --text-warning: #D9A44E;
        --text-error: #E06B5F;
        
        --accent-color: #4CAF87;
        --accent-rgb: {hex_to_rgb("#4CAF87")};
        --box-shadow-sm: 0 2px 4px 0 rgba(0, 0, 0, 0.4);
        --box-shadow-md: 0 4px 12px 0 rgba(0, 0, 0, 0.6);
        --box-shadow-lg: 0 8px 30px 0 rgba(0, 0, 0, 0.8);
    }}
    
    /* Hide Streamlit's default sidebar & nav components instantly */
    [data-testid="stSidebar"],
    [data-testid="stSidebarCollapsedControl"],
    [data-testid="stSidebarNav"] {{
        display: none !important;
        visibility: hidden !important;
        width: 0 !important;
        height: 0 !important;
        overflow: hidden !important;
    }}

    /* Expand main content container to full width */
    [data-testid="stAppViewContainer"] > .main,
    section.main {{
        margin-left: 0 !important;
        padding-left: 1rem !important;
    }}

    /* Prevent duplicate password reveal icons on focus across Edge, Chrome, Safari, and WebKit */
    input[type="password"]::-ms-reveal,
    input[type="password"]::-ms-clear,
    input[type="password"]::-webkit-contacts-auto-fill-button,
    input[type="password"]::-webkit-credentials-auto-fill-button,
    input::-ms-reveal,
    input::-ms-clear {{
        display: none !important;
        visibility: hidden !important;
        width: 0 !important;
        height: 0 !important;
        opacity: 0 !important;
        pointer-events: none !important;
        -webkit-appearance: none !important;
        appearance: none !important;
    }}

    /* Ensure exactly one password visibility toggle icon exists per field */
    div[data-testid="stTextInput"]:has(input[type="password"]) div[data-testid="stInputPasswordToggle"]:nth-of-type(n+2),
    div[data-testid="stTextInput"]:has(input[type="password"]) button[data-testid="stInputPasswordToggleButton"]:nth-of-type(n+2) {{
        display: none !important;
        visibility: hidden !important;
        pointer-events: none !important;
    }}

    /* Ensure Streamlit App Background & Text match Warm Sand / Dark theme with smooth transitions */
    .stApp {{
        background-color: var(--color-bg-page) !important;
        color: var(--color-text-primary) !important;
        transition: background-color 240ms ease, border-color 240ms ease, color 240ms ease !important;
    }}
    
    /* Global smooth 240ms theme transitions */
    button, input, select, textarea, .stButton > button, div[data-testid="stVerticalBlock"], .custom-card, .step-card {{
        transition: background-color 240ms ease, border-color 240ms ease, color 240ms ease !important;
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

