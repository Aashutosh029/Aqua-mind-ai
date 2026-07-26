"""
Groundwater Charts Component for AquaMind AI.
"""
import streamlit as st
import pandas as pd
import textwrap

def render_groundwater_charts(trends: list) -> None:
    """Renders historical depletion trends, gracefully handling missing volume data."""
    
    if not trends:
        html = textwrap.dedent("""
            <div class="custom-card" style="padding: 30px; text-align: center; border: 1px dashed rgba(8A, 78, 62, 0.2); background-color: rgba(var(--text-primary-rgb), 0.02); border-radius: 12px; margin-bottom: 24px;">
                <h4 style="margin: 0 0 10px 0; font-family: var(--font-display); color: var(--text-secondary); font-size: 1.15rem; display: flex; align-items: center; justify-content: center; gap: 6px;">
                    <i class="lucide lucide-bar-chart-2"></i> Insufficient Trend Data
                </h4>
                <p style="margin: 0; font-size: 0.9rem; color: var(--text-secondary); line-height: 1.6; font-family: var(--font-sans);">
                    Not enough historical groundwater data exists to formulate reliable trends for this district.
                </p>
            </div>
        """)
        st.markdown(html.replace('\n', ''), unsafe_allow_html=True)
        return
        
    st.markdown(
        f"<h3 style='font-family: var(--font-display); margin-bottom: 20px; display: flex; align-items: center; gap: 8px;'>"
        f"<i class='lucide lucide-trending-up' style='color: var(--secondary-color);'></i> Historical Depletion Trends"
        f"</h3>",
        unsafe_allow_html=True
    )
    
    # Process valid fields
    periods = []
    water_levels = []
    extractions = []
    recharges = []
    
    has_volumetric = False
    
    for record in trends:
        periods.append(record.get("year", record.get("period")))
        water_levels.append(record.get("depth", record.get("water_level")))
        
        ext = record.get("extraction_volume_m3")
        rec = record.get("recharge_rate_m3")
        
        if ext is not None or rec is not None:
            has_volumetric = True
            
        extractions.append(ext)
        recharges.append(rec)
        
    df_level = pd.DataFrame({
        "Year": periods,
        "Depth Below Ground Level (m bgl)": water_levels
    }).set_index("Year")
    
    chart_cols = st.columns(2)
    
    with chart_cols[0]:
        st.markdown("#### Water Table Depth Trend")
        st.line_chart(df_level["Depth Below Ground Level (m bgl)"], height=240)
        
    with chart_cols[1]:
        st.markdown("#### Water Extraction vs Recharge Volumes")
        if has_volumetric:
            df_volumes = pd.DataFrame({
                "Year": periods,
                "Extraction Vol (m³)": extractions,
                "Recharge Vol (m³)": recharges
            }).set_index("Year")
            st.bar_chart(df_volumes, height=240)
        else:
            html = textwrap.dedent("""
                <div class="custom-card" style="padding: 24px; text-align: center; border: 1px dashed rgba(var(--text-secondary-rgb), 0.2); background-color: rgba(var(--text-primary-rgb), 0.02); border-radius: 12px; height: 240px; display: flex; flex-direction: column; justify-content: center;">
                    <i class="lucide lucide-inbox" style="font-size: 2rem; color: var(--text-secondary); margin-bottom: 8px;"></i>
                    <p style="margin: 0; font-size: 0.9rem; color: var(--text-secondary);">
                        Volumetric flow telemetry (extraction/recharge) is currently unavailable for this location.
                    </p>
                </div>
            """)
            st.markdown(html.replace('\n', ''), unsafe_allow_html=True)
