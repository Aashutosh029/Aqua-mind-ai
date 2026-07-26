"""
Dashboard and info card components package for AquaMind AI Frontend.
Exports modular UI components for crops, water strategy, section headers, and alerts.
"""
from app.components.cards.crop_card import render_crop_recommendation_card, get_suitability_badge_props
from app.components.cards.water_strategy_card import render_water_strategy_card
from app.components.cards.alert_card import render_alert_card, render_alerts_section
from app.components.cards.section_header import render_section_header

__all__ = [
    "render_crop_recommendation_card",
    "get_suitability_badge_props",
    "render_water_strategy_card",
    "render_alert_card",
    "render_alerts_section",
    "render_section_header",
]
