"""
Empty State Components for AquaMind AI Frontend.
Renders clean visual placeholders for missing data states or required action targets.
"""
import streamlit as st
from typing import Optional, Callable


def render_empty_state(
    title: str,
    message: str,
    icon: str = "search",
    action_label: Optional[str] = None,
    on_action: Optional[Callable[[], None]] = None,
    key: Optional[str] = None
) -> None:
    """
    Renders an empty state block with an optional action button.
    Supports Lucide icon names (defaults to search).
    """
    st.markdown(
        f"<div class='custom-card' style='text-align: center; padding: var(--spacing-xl) var(--spacing-md); border: 1.5px dashed var(--border-color); background: rgba(var(--border-rgb), 0.05);'>"
        f"<div style='font-size: 2.8rem; color: var(--text-secondary); margin-bottom: var(--spacing-md);'><i class='lucide lucide-{icon}'></i></div>"
        f"<h4 style='font-family: var(--font-display); margin-bottom: var(--spacing-sm);'>{title}</h4>"
        f"<p style='color: var(--text-secondary); max-width: 480px; margin: 0 auto; line-height: 1.6; font-size: var(--font-size-small);'>"
        f"{message}"
        f"</p>"
        f"</div>",
        unsafe_allow_html=True
    )
    
    if action_label and on_action:
        st.markdown("<br>", unsafe_allow_html=True)
        cols = st.columns([1, 1, 1])
        with cols[1]:
            if st.button(action_label, key=key):
                on_action()


def render_no_reports_state(on_generate: Optional[Callable[[], None]] = None) -> None:
    """Displays empty state when no reports exist."""
    render_empty_state(
        title="No Reports Generated Yet",
        message="Generate a water security audit or crop suitability log to compile regional statistics into printable PDFs.",
        icon="file-warning",
        action_label="Create Audit Report" if on_generate else None,
        on_action=on_generate,
        key="empty_reports_action_btn"
    )


def render_no_recommendations_state(on_start_wizard: Optional[Callable[[], None]] = None) -> None:
    """Displays empty state when no crop recommendations exist."""
    render_empty_state(
        title="No Recommendations History",
        message="Submit soil nutrients (N-P-K) and physical climate parameters in our advisor wizard to calculate optimal crop yields.",
        icon="sprout",
        action_label="Start Advisor Wizard" if on_start_wizard else None,
        on_action=on_start_wizard,
        key="empty_recs_action_btn"
    )


def render_no_weather_state() -> None:
    """Displays empty state when weather data is offline."""
    render_empty_state(
        title="Weather Telemetry Unavailable",
        message="We are currently unable to query live climate sensors. Check your network or district settings.",
        icon="cloud-off"
    )


def render_no_groundwater_state() -> None:
    """Displays empty state when groundwater data is offline."""
    render_empty_state(
        title="Aquifer Telemetry Offline",
        message="Hydro-geological subsurface sensors did not return active water table readings for this region.",
        icon="droplets"
    )
