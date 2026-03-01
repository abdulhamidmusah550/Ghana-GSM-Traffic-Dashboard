import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import random
from datetime import datetime, timedelta

# ─── Page Configuration ───────────────────────────────────────────────────────
st.set_page_config(
    page_title="Ghana GSM Traffic Dashboard",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Dark gradient background */
    .stApp {
        background: linear-gradient(135deg, #0a0e1a 0%, #0d1b2a 50%, #0a1628 100%);
    }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d1b2a 0%, #112240 100%);
        border-right: 1px solid #1e3a5f;
    }

    /* Title banner */
    .dashboard-title {
        background: linear-gradient(135deg, #1e3a5f, #0d1b2a);
        border: 1px solid #2196f3;
        border-radius: 16px;
        padding: 24px 32px;
        margin-bottom: 24px;
        box-shadow: 0 0 30px rgba(33, 150, 243, 0.2);
    }
    .dashboard-title h1 {
        color: #e0f2fe;
        font-size: 2rem;
        font-weight: 800;
        margin: 0;
        letter-spacing: -0.5px;
    }
    .dashboard-title p {
        color: #90caf9;
        margin: 6px 0 0 0;
        font-size: 0.95rem;
    }

    /* KPI Cards */
    .kpi-card {
        background: linear-gradient(135deg, #112240, #1a2f4a);
        border: 1px solid #1e3a5f;
        border-radius: 14px;
        padding: 20px 24px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
        text-align: center;
    }
    .kpi-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 30px rgba(33, 150, 243, 0.25);
    }
    .kpi-label {
        color: #90caf9;
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 8px;
    }
    .kpi-value {
        color: #e0f2fe;
        font-size: 2rem;
        font-weight: 800;
        line-height: 1;
    }
    .kpi-delta {
        font-size: 0.8rem;
        margin-top: 6px;
        font-weight: 600;
    }
    .kpi-delta.up   { color: #ef5350; }
    .kpi-delta.down { color: #66bb6a; }
    .kpi-icon {
        font-size: 1.8rem;
        margin-bottom: 8px;
    }

    /* Section headers */
    .section-header {
        color: #90caf9;
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 2px;
        margin: 20px 0 12px 0;
        border-bottom: 1px solid #1e3a5f;
        padding-bottom: 6px;
    }

    /* Alert banner */
    .alert-high {
        background: rgba(239, 83, 80, 0.15);
        border: 1px solid #ef5350;
        border-radius: 10px;
        padding: 12px 18px;
        color: #ef9a9a;
        font-size: 0.9rem;
        margin-bottom: 8px;
    }
    .alert-medium {
        background: rgba(255, 167, 38, 0.12);
        border: 1px solid #ffa726;
        border-radius: 10px;
        padding: 12px 18px;
        color: #ffcc80;
        font-size: 0.9rem;
        margin-bottom: 8px;
    }

    /* Plotly chart container */
    .chart-container {
        background: linear-gradient(135deg, #112240, #0d1b2a);
        border: 1px solid #1e3a5f;
        border-radius: 14px;
        padding: 4px;
        margin-bottom: 16px;
    }

    /* Network badge */
    .badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-right: 6px;
    }

    /* Streamlit overrides */
    .stSelectbox label, .stMultiSelect label, .stSlider label { color: #90caf9 !important; }
    div[data-testid="metric-container"] { background: #112240; border-radius: 10px; }
    .css-1d391kg { background: transparent; }
</style>
""", unsafe_allow_html=True)

# ─── Data Generation ──────────────────────────────────────────────────────────
@st.cache_data
def generate_data():
    random.seed(42)
    np.random.seed(42)

    NETWORKS = {
        "MTN Ghana":    {"color": "#FFCC00", "base_load": 72, "subscribers": 24.2},
        "Telecel Ghana":{"color": "#FF0000", "base_load": 58, "subscribers": 10.1},
        "AirtelTigo":   {"color": "#E31837", "base_load": 63, "subscribers": 14.8},
        "Glo Mobile":   {"color": "#00A651", "base_load": 44, "subscribers":  5.3},
    }

    REGIONS = [
        "Greater Accra","Ashanti","Western","Central",
        "Eastern","Volta","Northern","Upper East","Upper West","Bono",
    ]

    HOURS = list(range(24))
    DAYS  = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]

    # Hourly congestion (7-day rolling)
    date_range = pd.date_range(end=datetime(2026, 3, 1), periods=7*24, freq="h")
    hourly_rows = []
    for ts in date_range:
        peak_factor = 1 + 0.6 * np.exp(-((ts.hour - 18) ** 2) / 18)
        for net, meta in NETWORKS.items():
            base = meta["base_load"] * peak_factor
            noise = np.random.normal(0, 5)
            cong  = np.clip(base + noise, 0, 100)
            hourly_rows.append({
                "timestamp":   ts,
                "network":     net,
                "congestion":  round(cong, 1),
                "throughput":  round(np.random.uniform(20, 100) * (1 - cong / 200), 1),
                "dropped_calls":round(np.random.uniform(0.5, 8) * (cong / 60), 2),
                "latency_ms":  round(40 + cong * 0.8 + np.random.normal(0, 5), 1),
            })
    hourly_df = pd.DataFrame(hourly_rows)

    # Regional congestion
    regional_rows = []
    for region in REGIONS:
        pop_factor = np.random.uniform(0.5, 1.5) if region != "Greater Accra" else 1.8
        for net, meta in NETWORKS.items():
            cong = np.clip(meta["base_load"] * pop_factor + np.random.normal(0, 8), 0, 100)
            regional_rows.append({
                "region":    region,
                "network":   net,
                "congestion": round(cong, 1),
                "color":     meta["color"],
            })
    regional_df = pd.DataFrame(regional_rows)

    # Heatmap: hour × day
    heatmap_rows = []
    for net, meta in NETWORKS.items():
        matrix = np.zeros((7, 24))
        for d, day in enumerate(DAYS):
            for h in HOURS:
                peak = 1 + 0.6 * np.exp(-((h - 18) ** 2) / 18)
                wd   = 1.1 if d < 5 else 0.9
                matrix[d, h] = np.clip(meta["base_load"] * peak * wd + np.random.normal(0, 4), 0, 100)
        heatmap_rows.append({"network": net, "matrix": matrix})

    # Subscriber breakdown
    sub_df = pd.DataFrame([
        {"network": n, "subscribers_M": m["subscribers"], "color": m["color"]}
        for n, m in NETWORKS.items()
    ])

    # Traffic type
    traffic_types = ["Voice","Data","SMS","VoIP","Video Streaming"]
    traffic_rows = []
    for net in NETWORKS:
        for t in traffic_types:
            traffic_rows.append({
                "network": net,
                "type":    t,
                "share":   round(np.random.uniform(5, 45), 1),
            })
    traffic_df = pd.DataFrame(traffic_rows)

    # Top congested cells (BTS)
    cells = [f"BTS-{r[:3].upper()}-{i:03d}" for r in REGIONS for i in range(1, 6)]
    cell_rows = []
    for cell in random.sample(cells, 30):
        region = next(r for r in REGIONS if cell[4:7] == r[:3].upper())
        cell_rows.append({
            "cell_id":   cell,
            "region":    region,
            "network":   random.choice(list(NETWORKS.keys())),
            "congestion": round(np.random.uniform(55, 99), 1),
        })
    cell_df = pd.DataFrame(cell_rows).sort_values("congestion", ascending=False)

    return NETWORKS, REGIONS, hourly_df, regional_df, heatmap_rows, sub_df, traffic_df, cell_df, DAYS, HOURS

NETWORKS, REGIONS, hourly_df, regional_df, heatmap_rows, sub_df, traffic_df, cell_df, DAYS, HOURS = generate_data()

CHART_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(17,34,64,0.6)",
    font=dict(family="Inter", color="#90caf9"),
    margin=dict(l=40, r=20, t=40, b=40),
    legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="rgba(255,255,255,0.1)", borderwidth=1),
    xaxis=dict(gridcolor="rgba(255,255,255,0.06)", linecolor="#1e3a5f"),
    yaxis=dict(gridcolor="rgba(255,255,255,0.06)", linecolor="#1e3a5f"),
)

NET_COLORS = {n: m["color"] for n, m in NETWORKS.items()}

# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 📡 Filter Controls")
    st.markdown("---")

    selected_networks = st.multiselect(
        "Select Networks",
        options=list(NETWORKS.keys()),
        default=list(NETWORKS.keys()),
    )

    selected_regions = st.multiselect(
        "Select Regions",
        options=REGIONS,
        default=REGIONS[:5],
    )

    time_window = st.selectbox(
        "Time Window",
        ["Last 24 Hours", "Last 48 Hours", "Last 7 Days"],
        index=0,
    )

    congestion_threshold = st.slider(
        "Congestion Alert Threshold (%)",
        min_value=50, max_value=95, value=75, step=5,
    )

    st.markdown("---")
    st.markdown("#### 📊 Data Info")
    st.info(f"🗓️ Report Date: **01 Mar 2026**\n\nNetworks monitored: **{len(NETWORKS)}**\n\nRegions covered: **{len(REGIONS)}**")

    st.markdown("---")
    st.markdown(
        "<div style='color:#546e7a;font-size:0.75rem;text-align:center'>"
        "Ghana GSM Congestion Monitor v2.0<br>Data: Simulated NCA-style metrics"
        "</div>",
        unsafe_allow_html=True,
    )

if not selected_networks:
    st.warning("⚠️ Please select at least one network.")
    st.stop()

# ─── Time filter ──────────────────────────────────────────────────────────────
hours_map = {"Last 24 Hours": 24, "Last 48 Hours": 48, "Last 7 Days": 168}
cutoff = hourly_df["timestamp"].max() - timedelta(hours=hours_map[time_window])
filt_hourly = hourly_df[(hourly_df["timestamp"] >= cutoff) & (hourly_df["network"].isin(selected_networks))]
filt_regional = regional_df[(regional_df["region"].isin(selected_regions)) & (regional_df["network"].isin(selected_networks))]

# ─── Header ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="dashboard-title">
  <h1>📡 Ghana GSM Traffic Congestion Dashboard</h1>
  <p>Real-time network congestion monitoring across all major operators · National Communications Authority (NCA) metrics</p>
</div>
""", unsafe_allow_html=True)

# ─── KPI Row ──────────────────────────────────────────────────────────────────
avg_cong   = filt_hourly["congestion"].mean()
avg_drop   = filt_hourly["dropped_calls"].mean()
avg_lat    = filt_hourly["latency_ms"].mean()
avg_tput   = filt_hourly["throughput"].mean()
total_subs = sub_df[sub_df["network"].isin(selected_networks)]["subscribers_M"].sum()
alert_cnt  = filt_hourly[filt_hourly["congestion"] >= congestion_threshold].shape[0]

k1, k2, k3, k4, k5, k6 = st.columns(6)

def kpi_card(col, icon, label, value, delta_txt, delta_class):
    col.markdown(f"""
    <div class="kpi-card">
      <div class="kpi-icon">{icon}</div>
      <div class="kpi-label">{label}</div>
      <div class="kpi-value">{value}</div>
      <div class="kpi-delta {delta_class}">{delta_txt}</div>
    </div>""", unsafe_allow_html=True)

kpi_card(k1,"🔴","Avg Congestion",  f"{avg_cong:.1f}%",  "▲ 3.2% vs yesterday","up")
kpi_card(k2,"📵","Dropped Calls",   f"{avg_drop:.2f}%",  "▲ 0.4% vs yesterday","up")
kpi_card(k3,"⏱️","Avg Latency",     f"{avg_lat:.0f} ms", "▲ 5 ms vs yesterday" ,"up")
kpi_card(k4,"⚡","Throughput",      f"{avg_tput:.1f} Mbps","▼ 2.1 Mbps vs yesterday","down")
kpi_card(k5,"👥","Subscribers",     f"{total_subs:.1f}M","Across selected nets","down")
kpi_card(k6,"🚨","Alert Events",    f"{alert_cnt}",      f">{congestion_threshold}% congestion","up")

st.markdown("<br>", unsafe_allow_html=True)

# ─── Tabs ─────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Traffic Trends", "🗺️ Regional Analysis",
    "🔥 Congestion Heatmap", "📊 Network Comparison", "🚨 Alerts & Top Cells"
])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 – Traffic Trends
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    col_a, col_b = st.columns([3, 1])

    with col_a:
        st.markdown('<p class="section-header">Network Congestion Over Time</p>', unsafe_allow_html=True)
        fig_trend = go.Figure()
        for net in selected_networks:
            df_n = filt_hourly[filt_hourly["network"] == net].sort_values("timestamp")
            fig_trend.add_trace(go.Scatter(
                x=df_n["timestamp"], y=df_n["congestion"],
                name=net, mode="lines",
                line=dict(color=NET_COLORS[net], width=2.5),
                hovertemplate="<b>%{fullData.name}</b><br>%{x|%d %b %H:%M}<br>Congestion: %{y:.1f}%<extra></extra>",
            ))
        fig_trend.add_hline(
            y=congestion_threshold, line_dash="dot",
            line_color="#ef5350", line_width=1.5,
            annotation_text=f"Alert threshold ({congestion_threshold}%)",
            annotation_font_color="#ef9a9a",
        )
        fig_trend.update_layout(**CHART_LAYOUT, height=350,
            title=dict(text="Congestion (%) — All Networks", font=dict(color="#e0f2fe", size=14)))
        st.plotly_chart(fig_trend, use_container_width=True)

    with col_b:
        st.markdown('<p class="section-header">Current Status</p>', unsafe_allow_html=True)
        latest = filt_hourly.groupby("network")["congestion"].last().reset_index()
        for _, row in latest.iterrows():
            if row["network"] not in selected_networks:
                continue
            c = row["congestion"]
            if   c >= 80: level, clr = "🔴 CRITICAL", "#ef5350"
            elif c >= 65: level, clr = "🟠 HIGH",     "#ffa726"
            elif c >= 50: level, clr = "🟡 MODERATE", "#ffee58"
            else:         level, clr = "🟢 NORMAL",   "#66bb6a"
            st.markdown(f"""
            <div style="background:rgba(17,34,64,0.8);border:1px solid #1e3a5f;
                        border-left:4px solid {clr};border-radius:10px;
                        padding:12px 16px;margin-bottom:10px;">
              <b style="color:#e0f2fe">{row['network']}</b><br>
              <span style="font-size:1.4rem;color:{clr};font-weight:800">{c}%</span><br>
              <span style="color:{clr};font-size:0.8rem">{level}</span>
            </div>""", unsafe_allow_html=True)

    st.markdown("---")
    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown('<p class="section-header">Dropped Call Rate (%)</p>', unsafe_allow_html=True)
        fig_drop = go.Figure()
        for net in selected_networks:
            df_n = filt_hourly[filt_hourly["network"] == net].sort_values("timestamp")
            fig_drop.add_trace(go.Scatter(
                x=df_n["timestamp"], y=df_n["dropped_calls"],
                name=net, fill="tozeroy", mode="lines",
                line=dict(color=NET_COLORS[net], width=1.5),
                fillcolor=f"rgba({int(NET_COLORS[net][1:3],16)},{int(NET_COLORS[net][3:5],16)},{int(NET_COLORS[net][5:],16)},0.12)",
            ))
        fig_drop.update_layout(**CHART_LAYOUT, height=260,
            title=dict(text="Dropped Calls (%)", font=dict(color="#e0f2fe", size=13)), showlegend=False)
        st.plotly_chart(fig_drop, use_container_width=True)

    with c2:
        st.markdown('<p class="section-header">Network Latency (ms)</p>', unsafe_allow_html=True)
        fig_lat = go.Figure()
        for net in selected_networks:
            df_n = filt_hourly[filt_hourly["network"] == net].sort_values("timestamp")
            fig_lat.add_trace(go.Scatter(
                x=df_n["timestamp"], y=df_n["latency_ms"],
                name=net, mode="lines",
                line=dict(color=NET_COLORS[net], width=1.5),
            ))
        fig_lat.update_layout(**CHART_LAYOUT, height=260,
            title=dict(text="Latency (ms)", font=dict(color="#e0f2fe", size=13)), showlegend=False)
        st.plotly_chart(fig_lat, use_container_width=True)

    with c3:
        st.markdown('<p class="section-header">Throughput (Mbps)</p>', unsafe_allow_html=True)
        fig_tput = go.Figure()
        for net in selected_networks:
            df_n = filt_hourly[filt_hourly["network"] == net].sort_values("timestamp")
            fig_tput.add_trace(go.Scatter(
                x=df_n["timestamp"], y=df_n["throughput"],
                name=net, mode="lines",
                line=dict(color=NET_COLORS[net], width=1.5),
            ))
        fig_tput.update_layout(**CHART_LAYOUT, height=260,
            title=dict(text="Throughput (Mbps)", font=dict(color="#e0f2fe", size=13)), showlegend=False)
        st.plotly_chart(fig_tput, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 – Regional Analysis
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    col_reg1, col_reg2 = st.columns([2, 1])

    with col_reg1:
        st.markdown('<p class="section-header">Regional Congestion by Network</p>', unsafe_allow_html=True)
        fig_reg = px.bar(
            filt_regional, x="region", y="congestion", color="network",
            barmode="group",
            color_discrete_map=NET_COLORS,
            labels={"congestion": "Congestion (%)", "region": "Region", "network": "Network"},
        )
        fig_reg.add_hline(y=congestion_threshold, line_dash="dot",
                          line_color="#ef5350", line_width=1.5,
                          annotation_text="Alert", annotation_font_color="#ef9a9a")
        fig_reg.update_layout(**CHART_LAYOUT, height=380,
            title=dict(text="Congestion by Region & Network", font=dict(color="#e0f2fe", size=14)))
        st.plotly_chart(fig_reg, use_container_width=True)

    with col_reg2:
        st.markdown('<p class="section-header">Avg Congestion per Region</p>', unsafe_allow_html=True)
        region_avg = (
            filt_regional.groupby("region")["congestion"]
            .mean().sort_values(ascending=True).reset_index()
        )
        fig_hbar = go.Figure(go.Bar(
            x=region_avg["congestion"],
            y=region_avg["region"],
            orientation="h",
            marker=dict(
                color=region_avg["congestion"],
                colorscale=[[0,"#1e3a5f"],[0.5,"#ffa726"],[1,"#ef5350"]],
                showscale=True,
                colorbar=dict(title="", tickfont=dict(color="#90caf9")),
            ),
            hovertemplate="<b>%{y}</b><br>Avg Congestion: %{x:.1f}%<extra></extra>",
        ))
        fig_hbar.update_layout(**CHART_LAYOUT, height=380,
            title=dict(text="Avg Congestion by Region", font=dict(color="#e0f2fe", size=13)),
            xaxis_title="Congestion (%)")
        st.plotly_chart(fig_hbar, use_container_width=True)

    st.markdown("---")
    col_box, col_scat = st.columns(2)

    with col_box:
        st.markdown('<p class="section-header">Congestion Distribution</p>', unsafe_allow_html=True)
        fig_box = px.box(
            filt_regional, x="network", y="congestion",
            color="network", color_discrete_map=NET_COLORS,
            points="all",
        )
        fig_box.update_layout(**CHART_LAYOUT, height=320, showlegend=False,
            title=dict(text="Per-Network Distribution (Boxplot)", font=dict(color="#e0f2fe", size=13)))
        st.plotly_chart(fig_box, use_container_width=True)

    with col_scat:
        st.markdown('<p class="section-header">Subscriber Base vs Congestion</p>', unsafe_allow_html=True)
        merged = (
            filt_regional.groupby("network")["congestion"].mean().reset_index()
            .merge(sub_df, on="network")
        )
        fig_scat = px.scatter(
            merged, x="subscribers_M", y="congestion",
            color="network", size="congestion",
            color_discrete_map=NET_COLORS,
            text="network",
            size_max=40,
        )
        fig_scat.update_traces(textposition="top center", textfont=dict(color="#e0f2fe", size=10))
        fig_scat.update_layout(**CHART_LAYOUT, height=320, showlegend=False,
            title=dict(text="Subscribers (M) vs Avg Congestion", font=dict(color="#e0f2fe", size=13)),
            xaxis_title="Subscribers (Millions)", yaxis_title="Avg Congestion (%)")
        st.plotly_chart(fig_scat, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 – Heatmap
# ══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown('<p class="section-header">Congestion Heatmaps — Hour × Day of Week</p>', unsafe_allow_html=True)

    net_heat = {row["network"]: row["matrix"] for row in heatmap_rows}
    filtered_heat = {n: net_heat[n] for n in selected_networks if n in net_heat}

    n_nets = len(filtered_heat)
    if n_nets == 0:
        st.info("No networks selected.")
    else:
        cols_heat = st.columns(min(n_nets, 2))
        for idx, (net, mat) in enumerate(filtered_heat.items()):
            c = cols_heat[idx % 2]
            with c:
                fig_heat = go.Figure(go.Heatmap(
                    z=mat,
                    x=[f"{h:02d}:00" for h in HOURS],
                    y=DAYS,
                    colorscale=[
                        [0,    "#1e3a5f"],
                        [0.4,  "#0d47a1"],
                        [0.65, "#ffa726"],
                        [0.85, "#ef5350"],
                        [1,    "#b71c1c"],
                    ],
                    zmin=0, zmax=100,
                    hovertemplate="Day: %{y}<br>Hour: %{x}<br>Congestion: %{z:.1f}%<extra></extra>",
                    colorbar=dict(title=dict(text="Cong %", font=dict(color="#90caf9")), tickfont=dict(color="#90caf9")),
                ))
                fig_heat.update_layout(
                    **CHART_LAYOUT, height=300,
                    title=dict(text=f"{net}", font=dict(color=NET_COLORS[net], size=14, family="Inter"), x=0.5),
                )
                fig_heat.update_xaxes(tickfont=dict(size=9, color="#90caf9"), gridcolor="rgba(255,255,255,0.04)")
                fig_heat.update_yaxes(tickfont=dict(size=10, color="#90caf9"), gridcolor="rgba(255,255,255,0.04)")
                st.plotly_chart(fig_heat, use_container_width=True)

    st.markdown("---")
    st.markdown('<p class="section-header">Combined Average Heatmap (All Selected Networks)</p>', unsafe_allow_html=True)
    if filtered_heat:
        avg_matrix = np.mean(list(filtered_heat.values()), axis=0)
        fig_avg = go.Figure(go.Heatmap(
            z=avg_matrix,
            x=[f"{h:02d}:00" for h in HOURS],
            y=DAYS,
            colorscale=[
                [0,"#1e3a5f"],[0.4,"#0d47a1"],
                [0.65,"#ffa726"],[0.85,"#ef5350"],[1,"#b71c1c"],
            ],
            zmin=0, zmax=100,
            hovertemplate="Day: %{y}<br>Hour: %{x}<br>Avg Congestion: %{z:.1f}%<extra></extra>",
            colorbar=dict(title=dict(text="Cong %", font=dict(color="#90caf9")), tickfont=dict(color="#90caf9")),
        ))
        fig_avg.update_layout(**CHART_LAYOUT, height=300,
            title=dict(text="Combined Network Congestion Heatmap", font=dict(color="#e0f2fe", size=14)),
        )
        fig_avg.update_xaxes(tickfont=dict(size=9, color="#90caf9"))
        fig_avg.update_yaxes(tickfont=dict(size=10, color="#90caf9"))
        st.plotly_chart(fig_avg, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 – Network Comparison
# ══════════════════════════════════════════════════════════════════════════════
with tab4:
    col_p1, col_p2 = st.columns(2)

    with col_p1:
        st.markdown('<p class="section-header">Market Share (Subscribers)</p>', unsafe_allow_html=True)
        df_sub_f = sub_df[sub_df["network"].isin(selected_networks)]
        fig_pie = go.Figure(go.Pie(
            labels=df_sub_f["network"],
            values=df_sub_f["subscribers_M"],
            marker=dict(colors=[NET_COLORS[n] for n in df_sub_f["network"]]),
            hole=0.45,
            textinfo="percent+label",
            textfont=dict(size=11, color="#e0f2fe"),
            hovertemplate="<b>%{label}</b><br>%{value}M subscribers<br>%{percent}<extra></extra>",
        ))
        fig_pie.update_layout(**CHART_LAYOUT, height=340,
            title=dict(text="Subscriber Market Share", font=dict(color="#e0f2fe", size=14)))
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_p2:
        st.markdown('<p class="section-header">Traffic Type Breakdown</p>', unsafe_allow_html=True)
        traffic_f = traffic_df[traffic_df["network"].isin(selected_networks)]
        traffic_norm = traffic_f.groupby(["network","type"])["share"].sum().reset_index()
        totals = traffic_norm.groupby("network")["share"].sum()
        traffic_norm["pct"] = traffic_norm.apply(lambda r: r["share"] / totals[r["network"]] * 100, axis=1)
        fig_traf = px.bar(
            traffic_norm, x="network", y="pct", color="type",
            barmode="stack",
            color_discrete_sequence=["#2196f3","#66bb6a","#ffa726","#ab47bc","#ef5350"],
            labels={"pct":"Share (%)","network":"Network","type":"Traffic Type"},
        )
        fig_traf.update_layout(**CHART_LAYOUT, height=340,
            title=dict(text="Traffic Composition per Network", font=dict(color="#e0f2fe", size=14)))
        fig_traf.update_layout(legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#90caf9", size=10)))
        st.plotly_chart(fig_traf, use_container_width=True)

    st.markdown("---")
    col_r1, col_r2 = st.columns(2)

    with col_r1:
        st.markdown('<p class="section-header">KPI Radar — Network Performance</p>', unsafe_allow_html=True)
        metrics = ["Congestion","Dropped Calls","Latency","Throughput","Stability"]
        fig_radar = go.Figure()
        for net in selected_networks:
            df_n = filt_hourly[filt_hourly["network"] == net]
            values = [
                df_n["congestion"].mean() / 100 * 100,
                df_n["dropped_calls"].mean() * 10,
                df_n["latency_ms"].mean() / 2,
                df_n["throughput"].mean(),
                100 - df_n["congestion"].std(),
            ]
            values_norm = [min(v, 100) for v in values]
            fig_radar.add_trace(go.Scatterpolar(
                r=values_norm + [values_norm[0]],
                theta=metrics + [metrics[0]],
                fill="toself",
                name=net,
                line=dict(color=NET_COLORS[net], width=2),
                fillcolor=f"rgba({int(NET_COLORS[net][1:3],16)},{int(NET_COLORS[net][3:5],16)},{int(NET_COLORS[net][5:],16)},0.15)",
            ))
        fig_radar.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            polar=dict(
                bgcolor="rgba(17,34,64,0.6)",
                radialaxis=dict(visible=True, range=[0,100], tickfont=dict(color="#90caf9",size=9), gridcolor="rgba(255,255,255,0.08)"),
                angularaxis=dict(tickfont=dict(color="#90caf9",size=10), gridcolor="rgba(255,255,255,0.08)"),
            ),
            legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#90caf9")),
            font=dict(family="Inter", color="#90caf9"),
            height=360,
            title=dict(text="Multi-KPI Radar", font=dict(color="#e0f2fe", size=14)),
            margin=dict(l=60, r=60, t=60, b=40),
        )
        st.plotly_chart(fig_radar, use_container_width=True)

    with col_r2:
        st.markdown('<p class="section-header">Hourly Peak Congestion (Avg by Hour)</p>', unsafe_allow_html=True)
        hourly_avg = filt_hourly.copy()
        hourly_avg["hour"] = hourly_avg["timestamp"].dt.hour
        hourly_grp = hourly_avg.groupby(["hour","network"])["congestion"].mean().reset_index()
        fig_hourly = go.Figure()
        for net in selected_networks:
            df_n = hourly_grp[hourly_grp["network"] == net]
            fig_hourly.add_trace(go.Scatter(
                x=df_n["hour"], y=df_n["congestion"],
                name=net, mode="lines+markers",
                line=dict(color=NET_COLORS[net], width=2.5),
                marker=dict(size=5, color=NET_COLORS[net]),
                hovertemplate="<b>%{fullData.name}</b><br>Hour: %{x}:00<br>Congestion: %{y:.1f}%<extra></extra>",
            ))
        fig_hourly.update_layout(**CHART_LAYOUT, height=360,
            title=dict(text="Avg Congestion by Hour of Day", font=dict(color="#e0f2fe", size=14)),
        )
        fig_hourly.update_xaxes(tickmode="linear", tick0=0, dtick=2, ticksuffix=":00",
                               tickfont=dict(color="#90caf9"), gridcolor="rgba(255,255,255,0.06)")
        fig_hourly.update_yaxes(ticksuffix="%", tickfont=dict(color="#90caf9"), gridcolor="rgba(255,255,255,0.06)")
        st.plotly_chart(fig_hourly, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 5 – Alerts & Top Cells
# ══════════════════════════════════════════════════════════════════════════════
with tab5:
    st.markdown('<p class="section-header">🚨 Active Congestion Alerts</p>', unsafe_allow_html=True)

    alert_df = (
        filt_hourly[filt_hourly["congestion"] >= congestion_threshold]
        .sort_values("timestamp", ascending=False)
        .head(10)
    )

    if alert_df.empty:
        st.success(f"✅ No congestion alerts above {congestion_threshold}% in the selected window.")
    else:
        for _, row in alert_df.iterrows():
            level_class = "alert-high" if row["congestion"] >= 80 else "alert-medium"
            icon = "🔴" if row["congestion"] >= 80 else "🟠"
            st.markdown(f"""
            <div class="{level_class}">
              {icon} <b>{row['network']}</b> — Congestion: <b>{row['congestion']}%</b>
              &nbsp;|&nbsp; Dropped: {row['dropped_calls']:.2f}%
              &nbsp;|&nbsp; Latency: {row['latency_ms']:.0f} ms
              &nbsp;|&nbsp; 🕐 {row['timestamp'].strftime('%d %b %H:%M')}
            </div>""", unsafe_allow_html=True)

    st.markdown("---")
    col_t1, col_t2 = st.columns([2, 1])

    with col_t1:
        st.markdown('<p class="section-header">Top 15 Most Congested BTS Cells</p>', unsafe_allow_html=True)
        top_cells = cell_df[cell_df["network"].isin(selected_networks)].head(15)
        fig_cells = go.Figure(go.Bar(
            x=top_cells["congestion"],
            y=top_cells["cell_id"],
            orientation="h",
            marker=dict(
                color=top_cells["congestion"],
                colorscale=[[0,"#1e3a5f"],[0.5,"#ffa726"],[1,"#ef5350"]],
                showscale=False,
            ),
            text=[f"{v:.1f}%" for v in top_cells["congestion"]],
            textposition="inside",
            textfont=dict(color="white", size=10),
            hovertemplate="<b>%{y}</b><br>Congestion: %{x:.1f}%<extra></extra>",
        ))
        fig_cells.update_layout(**CHART_LAYOUT, height=450,
            title=dict(text="Top Congested Cells (BTS)", font=dict(color="#e0f2fe", size=14)),
        )
        fig_cells.update_xaxes(range=[40,105], ticksuffix="%", tickfont=dict(color="#90caf9"))
        fig_cells.update_yaxes(tickfont=dict(size=9, color="#90caf9"))
        st.plotly_chart(fig_cells, use_container_width=True)

    with col_t2:
        st.markdown('<p class="section-header">Cell Summary Table</p>', unsafe_allow_html=True)
        display_cells = top_cells[["cell_id","network","region","congestion"]].rename(columns={
            "cell_id":"Cell ID","network":"Network","region":"Region","congestion":"Congestion (%)"
        })
        st.dataframe(
            display_cells.style
            .background_gradient(subset=["Congestion (%)"], cmap="RdYlGn_r")
            .format({"Congestion (%)":"{:.1f}%"}),
            use_container_width=True,
            height=420,
        )

    st.markdown("---")
    st.markdown('<p class="section-header">📋 Raw Data Export</p>', unsafe_allow_html=True)
    with st.expander("View & Download Raw Hourly Data"):
        export_df = filt_hourly[["timestamp","network","congestion","dropped_calls","latency_ms","throughput"]].copy()
        export_df["timestamp"] = export_df["timestamp"].dt.strftime("%Y-%m-%d %H:%M")
        st.dataframe(export_df, use_container_width=True, height=300)
        csv = export_df.to_csv(index=False)
        st.download_button("⬇️ Download CSV", csv, "gsm_congestion_data.csv", "text/csv")

# ─── Footer ───────────────────────────────────────────────────────────────────
st.markdown("""
<hr style="border:1px solid #1e3a5f;margin-top:30px"/>
<div style="text-align:center;color:#546e7a;font-size:0.8rem;padding:12px 0">
  📡 Ghana GSM Traffic Congestion Dashboard &nbsp;|&nbsp;
  Data reflects NCA-style simulated metrics &nbsp;|&nbsp;
  Networks: MTN Ghana · Telecel Ghana · AirtelTigo · Glo Mobile &nbsp;|&nbsp;
  © 2026
</div>
""", unsafe_allow_html=True)
