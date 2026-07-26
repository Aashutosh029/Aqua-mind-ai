"""
User-Friendly Exception Display Cards for AquaMind AI.
Formats python errors and backend failures safely without exposing internal details.
"""
import streamlit as st
from typing import Optional
from app.utils.errors import AquaMindError


def render_error_state(
    error: Exception,
    title: str = "An unexpected error occurred",
    user_message: Optional[str] = None
) -> None:
    """
    Renders an error card presenting user-friendly messages for exception instances.
    """
    display_message = user_message
    
    if not display_message:
        if isinstance(error, AquaMindError):
            display_message = error.message
        else:
            display_message = "The application encountered a system failure. Please try again later."

    error_html = f"""
    <div style="
        background-color: rgba(var(--primary-rgb), 0.08);
        border: 1px solid rgba(var(--primary-rgb), 0.2);
        border-left: 5px solid var(--primary-color);
        color: var(--primary-color);
        padding: var(--spacing-md);
        border-radius: var(--radius-md);
        margin-bottom: var(--spacing-md);
        box-shadow: var(--box-shadow-sm);
    ">
        <h4 style="margin-top: 0px; margin-bottom: var(--spacing-sm); color: var(--primary-color); display: flex; align-items: center; gap: 8px; font-family: var(--font-display);">
            <i class="lucide lucide-alert-triangle"></i> {title}
        </h4>
        <p style="margin: 0px; font-size: var(--font-size-small); line-height: 1.5; font-family: var(--font-sans);">
            {display_message}
        </p>
    </div>
    """
    st.markdown(error_html, unsafe_allow_html=True)


def render_404_error() -> None:
    """Renders page not found error."""
    st.markdown(
        f"<div class='custom-card' style='text-align: center; padding: var(--spacing-xl) var(--spacing-md); border: 1px solid rgba(var(--primary-rgb), 0.2); background: rgba(var(--primary-rgb), 0.04);'>"
        f"<div style='font-size: 2.8rem; color: var(--primary-color); margin-bottom: var(--spacing-md);'><i class='lucide lucide-search-x'></i></div>"
        f"<h4 style='font-family: var(--font-display); color: var(--primary-color); margin-bottom: var(--spacing-sm);'>404 - Page Not Found</h4>"
        f"<p style='color: var(--text-secondary); max-width: 480px; margin: 0 auto; line-height: 1.6; font-size: var(--font-size-small);'>"
        f"The requested page or resource route does not exist. Navigate back using the top progress tracker."
        f"</p>"
        f"</div>",
        unsafe_allow_html=True
    )


def render_500_error(error: Optional[Exception] = None) -> None:
    """Renders internal server error."""
    display_text = f"Details: {str(error)}" if error else "Internal server crash detected."
    st.markdown(
        f"<div class='custom-card' style='text-align: center; padding: var(--spacing-xl) var(--spacing-md); border: 1px solid rgba(var(--primary-rgb), 0.2); background: rgba(var(--primary-rgb), 0.04);'>"
        f"<div style='font-size: 2.8rem; color: var(--primary-color); margin-bottom: var(--spacing-md);'><i class='lucide lucide-server-crash'></i></div>"
        f"<h4 style='font-family: var(--font-display); color: var(--primary-color); margin-bottom: var(--spacing-sm);'>500 - Internal Server Error</h4>"
        f"<p style='color: var(--text-secondary); max-width: 480px; margin: 0 auto; line-height: 1.6; font-size: var(--font-size-small);'>"
        f"An unexpected system exception occurred inside our core processor. {display_text}"
        f"</p>"
        f"</div>",
        unsafe_allow_html=True
    )


def render_api_offline_error() -> None:
    """Renders backend REST API offline error."""
    st.markdown(
        f"<div class='custom-card' style='text-align: center; padding: var(--spacing-xl) var(--spacing-md); border: 1px solid rgba(var(--primary-rgb), 0.2); background: rgba(var(--primary-rgb), 0.04);'>"
        f"<div style='font-size: 2.8rem; color: var(--primary-color); margin-bottom: var(--spacing-md);'><i class='lucide lucide-wifi-off'></i></div>"
        f"<h4 style='font-family: var(--font-display); color: var(--primary-color); margin-bottom: var(--spacing-sm);'>REST API Service Offline</h4>"
        f"<p style='color: var(--text-secondary); max-width: 480px; margin: 0 auto; line-height: 1.6; font-size: var(--font-size-small);'>"
        f"We are unable to reach the AquaMind AI backend service. Please check if the uvicorn API server is running."
        f"</p>"
        f"</div>",
        unsafe_allow_html=True
    )


def render_network_error() -> None:
    """Renders connection timeout or resolution error."""
    st.markdown(
        f"<div class='custom-card' style='text-align: center; padding: var(--spacing-xl) var(--spacing-md); border: 1px solid rgba(var(--primary-rgb), 0.2); background: rgba(var(--primary-rgb), 0.04);'>"
        f"<div style='font-size: 2.8rem; color: var(--primary-color); margin-bottom: var(--spacing-md);'><i class='lucide lucide-globe'></i></div>"
        f"<h4 style='font-family: var(--font-display); color: var(--primary-color); margin-bottom: var(--spacing-sm);'>Network Connection Error</h4>"
        f"<p style='color: var(--text-secondary); max-width: 480px; margin: 0 auto; line-height: 1.6; font-size: var(--font-size-small);'>"
        f"The connection to the server timed out or failed to resolve. Check your local internet connectivity."
        f"</p>"
        f"</div>",
        unsafe_allow_html=True
    )
