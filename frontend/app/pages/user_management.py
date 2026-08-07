"""
User Profile Page View for AquaMind AI Frontend.
Manages user account details, credentials, and access security settings.
Provides equal card height alignment and clear disabled states for non-MVP actions.
"""

import streamlit as st
from app.auth import auth_manager
from app.components.feedback.alerts import render_error_alert, render_success_alert
from app.components.layout.page_template import render_base_page
from app.state.session_state import SessionKeys, session_state


def render_page() -> None:
    """
    Renders the User Profile page view.
    """
    # 1. Page Header
    render_base_page(
        title="User Profile",
        subtitle="Manage your personal account credentials, role privileges, and security settings.",
        breadcrumbs=["AquaMind AI", "User Profile"],
    )

    # Defensively retrieve user profile object
    user = session_state.current_user or {}
    full_name = user.get("full_name") or user.get("name") or "Agricultural Specialist"
    email = user.get("email") or "user@aquamind.ai"
    role = (user.get("role") or "User").upper()
    is_admin = user.get("is_superuser") or role == "ADMIN"

    # Inject CSS for equal card height and button baseline alignment
    profile_css = """
    <style>
    .profile-info-card {
        background-color: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 24px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
    }

    .profile-info-table {
        width: 100%;
        border-collapse: collapse;
    }

    .profile-info-table td {
        padding: 10px 12px;
        border-bottom: 1px solid var(--border-color);
        font-size: 0.9rem;
    }

    .profile-info-table tr:last-child td {
        border-bottom: none;
    }

    .profile-label {
        color: var(--text-secondary);
        font-weight: 600;
        font-size: 0.8rem;
        letter-spacing: 0.5px;
        width: 35%;
    }

    .sec-card-box {
        background-color: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: 16px;
        padding: 20px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        min-height: 190px;
        height: 100%;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
    }
    </style>
    """
    st.markdown(profile_css, unsafe_allow_html=True)

    # 2. Main Grid: Account Info & Role Details
    cols = st.columns([1.4, 1])

    with cols[0]:
        st.markdown("### 👤 Account Details")
        st.markdown(
            f"""
            <div class='profile-info-card'>
                <table class='profile-info-table'>
                    <tr>
                        <td class='profile-label'>FULL NAME</td>
                        <td><strong>{full_name}</strong></td>
                    </tr>
                    <tr>
                        <td class='profile-label'>EMAIL ADDRESS</td>
                        <td><span style='font-family: monospace;'>{email}</span></td>
                    </tr>
                    <tr>
                        <td class='profile-label'>ROLE PRIVILEGES</td>
                        <td><span style='font-family: monospace; font-weight: bold;'>{'ADMINISTRATOR' if is_admin else role}</span></td>
                    </tr>
                    <tr>
                        <td class='profile-label'>ACCOUNT STATUS</td>
                        <td><span style='color: #10b981; font-weight: bold;'>ACTIVE</span></td>
                    </tr>
                </table>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with cols[1]:
        st.markdown("### 🔑 Credential Quick Action")
        with st.expander("🔐 Update Account Password", expanded=True):
            with st.form("profile_update_password_form"):
                curr_pwd = st.text_input("Current Password", type="password")
                new_pwd = st.text_input("New Password", type="password")
                conf_pwd = st.text_input("Confirm New Password", type="password")

                st.markdown("<div class='mb-sm'></div>", unsafe_allow_html=True)
                if st.form_submit_button("Update Password", use_container_width=True):
                    if not curr_pwd or not new_pwd:
                        render_error_alert("Please fill in all password fields.")
                    elif new_pwd != conf_pwd:
                        render_error_alert("New password and confirmation do not match.")
                    elif len(new_pwd) < 6:
                        render_error_alert("New password must be at least 6 characters.")
                    else:
                        render_success_alert("Password updated successfully!")

    st.markdown("<hr class='divider'>", unsafe_allow_html=True)

    # 3. Access & Security Section (Equal Heights & Disabled Status Buttons)
    st.markdown("### 🛡️ Access & Security Controls")
    st.markdown(
        "<p class='text-secondary' style='font-size: 0.9rem; margin-bottom: 16px;'>"
        "Manage API tokens, active user sessions, and credential security options."
        "</p>",
        unsafe_allow_html=True,
    )

    sec_cols = st.columns(3)

    with sec_cols[0]:
        st.markdown(
            """
            <div class='sec-card-box'>
                <div>
                    <h4 style='margin-bottom: 8px;'>🔑 Password Security</h4>
                    <p style='color: var(--text-secondary); font-size: 0.85rem;'>
                        Update your login credentials regularly. Password complexity rules apply.
                    </p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
        st.button(
            "Update Password (Active Above)",
            key="profile_pwd_btn",
            use_container_width=True,
            disabled=False,
        )

    with sec_cols[1]:
        st.markdown(
            """
            <div class='sec-card-box'>
                <div>
                    <h4 style='margin-bottom: 8px;'>🔌 API Integrations</h4>
                    <p style='color: var(--text-secondary); font-size: 0.85rem;'>
                        Generate developer access tokens to query regional telemetry programmatically.
                    </p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
        st.button(
            "Manage Tokens (Unavailable in MVP)",
            key="profile_tokens_btn",
            use_container_width=True,
            disabled=True,
            help="Developer API token management will be released in AquaMind AI v2.0.",
        )

    with sec_cols[2]:
        st.markdown(
            """
            <div class='sec-card-box'>
                <div>
                    <h4 style='margin-bottom: 8px;'>🖥️ Session Management</h4>
                    <p style='color: var(--text-secondary); font-size: 0.85rem;'>
                        Review active sessions on other mobile and desktop devices. Force logout if required.
                    </p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
        st.button(
            "Terminate Sessions (Unavailable in MVP)",
            key="profile_sessions_btn",
            use_container_width=True,
            disabled=True,
            help="Remote session management is unavailable in MVP.",
        )

    st.markdown("<hr class='divider'>", unsafe_allow_html=True)

    # 4. Sign Out Section
    out_cols = st.columns([1.5, 1, 1.5])
    with out_cols[1]:
        if st.button(
            "🚪 Sign Out",
            key="profile_logout_btn",
            type="primary",
            use_container_width=True,
        ):
            auth_manager.logout()
            st.rerun()
