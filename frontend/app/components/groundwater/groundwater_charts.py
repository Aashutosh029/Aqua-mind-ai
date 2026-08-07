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
        import plotly.graph_objects as go
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Scatter(
            x=periods,
            y=[round(float(v), 2) if v is not None else 0.0 for v in water_levels],
            mode='lines+markers',
            name='Depth',
            line=dict(color='#0284c7', width=3),
            marker=dict(size=6, color='#0369a1'),
            hovertemplate="<b>Year: %{x}</b><br>Depth Below Ground Level: <b>%{y:.2f} m bgl</b><extra></extra>"
        ))
        fig_trend.update_layout(
            margin=dict(l=10, r=10, t=10, b=10),
            height=240,
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            xaxis=dict(showgrid=True, gridcolor='rgba(128,128,128,0.15)', title=dict(text="Year", font=dict(size=11, color="gray"))),
            yaxis=dict(showgrid=True, gridcolor='rgba(128,128,128,0.15)', title=dict(text="Depth (m bgl)", font=dict(size=11, color="gray"))),
            showlegend=False
        )
        st.plotly_chart(fig_trend, use_container_width=True, config={'displayModeBar': False})
        st.markdown(
            "<p style='font-size: 0.8rem; color: var(--text-muted); margin-top: 4px; font-style: italic;'>"
            "Increasing groundwater depth (m bgl) indicates depletion. Decreasing depth indicates groundwater recovery."
            "</p>",
            unsafe_allow_html=True
        )
        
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
                <div class="custom-card" style="padding: 20px; text-align: center; border: 1px dashed rgba(128,128,128,0.3); background-color: rgba(128,128,128,0.04); border-radius: 10px; min-height: 240px; display: flex; flex-direction: column; justify-content: center; align-items: center;">
                    <i class="lucide lucide-droplets" style="font-size: 1.8rem; color: var(--text-secondary); margin-bottom: 8px;"></i>
                    <h5 style="margin: 0 0 6px 0; color: var(--text-primary); font-size: 0.95rem; font-weight: 600;">
                        No recharge telemetry is available for this location.
                    </h5>
                    <p style="margin: 0 0 6px 0; font-size: 0.85rem; color: var(--text-secondary); line-height: 1.5;">
                        The current groundwater dataset does not contain extraction/recharge telemetry measurements.
                    </p>
                    <span style="font-size: 0.78rem; color: var(--text-muted); font-style: italic;">
                        This visualization will automatically appear when telemetry becomes available.
                    </span>
                </div>
            """)
            st.markdown(html.replace('\n', ''), unsafe_allow_html=True)
