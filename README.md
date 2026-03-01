# 📡 Ghana GSM Traffic Congestion Dashboard

A comprehensive Streamlit dashboard for monitoring GSM network congestion across major mobile operators in Ghana.

## Features

- **📈 Traffic Trends** — Real-time congestion, dropped calls, latency & throughput charts
- **🗺️ Regional Analysis** — Congestion breakdown by Ghana's 10 regions
- **🔥 Heatmaps** — Hour × Day-of-week congestion heatmaps per network
- **📊 Network Comparison** — Market share, traffic types & KPI radar charts
- **🚨 Alerts & Top Cells** — Live alerts and top 15 most congested BTS cells

## Networks Monitored

| Network | Market Share |
|---|---|
| MTN Ghana | ~44% |
| AirtelTigo | ~27% |
| Telecel Ghana | ~18% |
| Glo Mobile | ~10% |

## Deployment

### Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

### Deploy to Streamlit Cloud

1. Push this repo to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Sign in with GitHub and select this repository
4. Set **Main file path** to `app.py`
5. Click **Deploy**

## Data

This dashboard uses simulated NCA-style (National Communications Authority) metrics. Data is generated deterministically for demonstration purposes.

---
© 2026 — Ghana GSM Congestion Monitor
