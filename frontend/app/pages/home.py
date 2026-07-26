"""
Home Page View for AquaMind AI.
Provides a clean introduction to the decision support platform.
"""
from app.pages import dashboard


def render_page() -> None:
    """
    Renders the Home page view, redirecting automatically to the Analytics Dashboard.
    """
    dashboard.render_page()
