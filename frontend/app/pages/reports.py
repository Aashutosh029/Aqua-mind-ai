import streamlit as st
import pandas as pd
from app.components.layout.page_template import render_base_page
from app.components.feedback.alerts import render_success_alert, render_error_alert
from app.state.session_state import session_state
from app.services.ai_report_service import ai_report_service
from app.services.district_service import district_service
import dateutil.parser

def render_report_data(report_data: dict):
    st.markdown("### <i class='lucide lucide-file-text'></i> Executive Summary", unsafe_allow_html=True)
    st.write(report_data.get("executive_summary", "N/A"))
    
    col1, col2 = st.columns(2)
    with col1:
        with st.expander("🌤️ Weather Analysis", expanded=True):
            st.write(report_data.get("weather_analysis", "N/A"))
        with st.expander("🌾 Agricultural Assessment"):
            st.write(report_data.get("agricultural_assessment", "N/A"))
        with st.expander("🌱 Crop Recommendation Review"):
            st.write(report_data.get("crop_recommendation_review", "N/A"))
            
    with col2:
        with st.expander("💧 Groundwater Analysis", expanded=True):
            st.write(report_data.get("groundwater_analysis", "N/A"))
        with st.expander("⚠️ Risk Assessment"):
            st.write(report_data.get("risk_assessment", "N/A"))
        with st.expander("🛡️ Water Conservation Suggestions"):
            st.write(report_data.get("water_conservation_suggestions", "N/A"))

    st.markdown("### <i class='lucide lucide-clipboard-list'></i> Action Plan", unsafe_allow_html=True)
    st.write(report_data.get("action_plan", "N/A"))

    st.markdown("### <i class='lucide lucide-check-circle'></i> Overall Conclusion", unsafe_allow_html=True)
    st.write(report_data.get("overall_conclusion", "N/A"))

def render_page() -> None:
    render_base_page(
        title="AI Reports Module",
        subtitle="Generate comprehensive, actionable agricultural reports powered by Gemini.",
        breadcrumbs=["AquaMind AI", "AI Reports"]
    )
    
    token = session_state.auth_token or ""
    
    tab_generate, tab_history = st.tabs(["Generate Report", "Report History"])
    
    with tab_generate:
        st.markdown("<h3 class='mt-md'>Generate New Report</h3>", unsafe_allow_html=True)
        from app.utils.location import render_location_selector
        selected_district_id, selected_name = render_location_selector(token, "report")
            
        if st.button("Generate AI Report", type="primary"):
            with st.spinner("Generating Report via Gemini (This may take 10-15 seconds)..."):
                try:
                    report = ai_report_service.generate_report(selected_district_id, token)
                    if report:
                        render_success_alert("Report Generated Successfully!")
                        st.session_state["latest_report"] = report
                    else:
                        render_error_alert("Failed to generate report.")
                except Exception as e:
                    render_error_alert(f"Error generating report: {str(e)}")
                        
        if "latest_report" in st.session_state:
            st.markdown("<hr>", unsafe_allow_html=True)
            st.markdown(f"## {st.session_state['latest_report'].get('report_name', 'Report')}")
            render_report_data(st.session_state["latest_report"].get("report_data", {}))
            
    with tab_history:
        st.markdown("<h3 class='mt-md'>Historical Reports</h3>", unsafe_allow_html=True)
        reports = ai_report_service.get_reports(token)
        
        if not reports:
            st.info("No historical reports found.")
        else:
            data = []
            for r in reports:
                try:
                    dt = dateutil.parser.isoparse(r["created_at"]).strftime("%Y-%m-%d %H:%M")
                except:
                    dt = r["created_at"]
                    
                data.append({
                    "ID": str(r["id"]),
                    "Name": r["report_name"],
                    "Date": dt
                })
                
            df = pd.DataFrame(data)
            st.dataframe(df, hide_index=True, use_container_width=True)
            
            st.markdown("#### View/Delete Report")
            selected_report_id = st.selectbox("Select Report ID", options=df["ID"].tolist())
            
            col1, col2 = st.columns([1, 4])
            with col1:
                if st.button("Delete Report", type="secondary"):
                    if ai_report_service.delete_report(selected_report_id, token):
                        render_success_alert("Deleted successfully. Refreshing...")
                        st.rerun()
                    else:
                        render_error_alert("Failed to delete.")
            with col2:
                if st.button("View Selected Report", type="primary"):
                    report = next((r for r in reports if str(r["id"]) == selected_report_id), None)
                    if report:
                        st.session_state["view_report"] = report
                        
            if "view_report" in st.session_state:
                st.markdown("<hr>", unsafe_allow_html=True)
                r = st.session_state["view_report"]
                st.markdown(f"## {r.get('report_name', 'Report')}")
                render_report_data(r.get("report_data", {}))
