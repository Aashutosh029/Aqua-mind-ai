import streamlit as st

def render_map_loading(message: str = "Loading Map Engine...") -> None:
    with st.spinner(message):
        st.markdown(
            f"""
            <div style="width: 100%; height: 500px; display: flex; align-items: center; justify-content: center; background-color: rgba(var(--text-primary-rgb), 0.05); border-radius: 8px;">
                <p style="color: var(--text-secondary); font-family: var(--font-sans);">{message}</p>
            </div>
            """,
            unsafe_allow_html=True
        )
