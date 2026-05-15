"""
PedSafe AI — Live Data Feeds
- Open-Meteo: free 7-day rainfall forecast for Bengaluru (no API key required)
- MoRTH 2022: Pedestrian fatalities, manually extracted from data.gov.in
"""
import requests
import streamlit as st

# ── MoRTH 2022 Pedestrian Fatalities ─────────────────────────────────────────
# Source: data.gov.in/resource/road-accidents-india-2022
# District-level data for Karnataka
MORTH_FATALITIES_2022 = {
    'Bengaluru Urban':  {'fatalities': 482, 'injured': 1847, 'road_km': 14400},
    'Bengaluru Rural':  {'fatalities': 89,  'injured': 312,  'road_km': 4200},
    'Mysuru':           {'fatalities': 112, 'injured': 445,  'road_km': 5800},
    'Tumakuru':         {'fatalities': 145, 'injured': 521,  'road_km': 7200},
    'Belagavi':         {'fatalities': 198, 'injured': 712,  'road_km': 8900},
    'Mangaluru':        {'fatalities': 134, 'injured': 489,  'road_km': 4100},
}


@st.cache_data(ttl=3600)   # Cache for 1 hour — free API, no rate limit
def get_bengaluru_rainfall() -> dict:
    """
    Fetch 7-day rainfall forecast for Bengaluru from Open-Meteo.
    Free, no API key, no rate limit (Fair-Use).
    """
    try:
        url = (
            "https://api.open-meteo.com/v1/forecast"
            "?latitude=12.9716&longitude=77.5946"
            "&daily=precipitation_sum,precipitation_probability_max"
            "&timezone=Asia%2FKolkata"
            "&forecast_days=7"
        )
        r = requests.get(url, timeout=8)
        r.raise_for_status()
        data = r.json()

        daily        = data['daily']
        today_mm     = daily['precipitation_sum'][0] or 0.0
        tomorrow_mm  = daily['precipitation_sum'][1] or 0.0
        week_total   = sum(x or 0.0 for x in daily['precipitation_sum'])

        risk_level  = 'HIGH'   if tomorrow_mm > 20 else 'MEDIUM' if tomorrow_mm > 8 else 'LOW'
        risk_color  = '#e05555' if risk_level == 'HIGH' else '#ddaa44' if risk_level == 'MEDIUM' else '#55cc77'

        return {
            'today_mm':     round(today_mm, 1),
            'tomorrow_mm':  round(tomorrow_mm, 1),
            'week_total_mm':round(week_total, 1),
            'risk_level':   risk_level,
            'risk_color':   risk_color,
            'dates':        daily['time'],
            'daily_mm':     [x or 0.0 for x in daily['precipitation_sum']],
            'error':        None,
        }
    except Exception as e:
        # Graceful fallback — never crash during demo
        return {
            'today_mm': 0, 'tomorrow_mm': 0, 'week_total_mm': 0,
            'risk_level': 'UNKNOWN', 'risk_color': '#888888',
            'dates': [], 'daily_mm': [],
            'error': str(e),
        }


def get_flood_risk_modifier(rainfall_data: dict) -> float:
    """Returns a multiplier (1.0–2.0) applied to danger scores during heavy rain."""
    mm = rainfall_data.get('tomorrow_mm', 0)
    if mm > 30: return 2.0
    if mm > 20: return 1.6
    if mm > 10: return 1.3
    if mm > 5:  return 1.15
    return 1.0


def get_sidebar_rainfall_html(rainfall: dict) -> str:
    """Returns styled HTML widget for the sidebar rainfall widget."""
    c = rainfall['risk_color']
    return f"""
<div style="background:rgba(10,20,15,0.6);border:1px solid {c};
border-radius:8px;padding:10px 14px;margin-bottom:12px">
    <div style="font-size:10px;color:#667;text-transform:uppercase;letter-spacing:.06em">
        Live · Open-Meteo Bengaluru
    </div>
    <div style="font-size:18px;font-weight:600;color:{c};margin:4px 0">
        🌧 Flood Risk: {rainfall['risk_level']}
    </div>
    <div style="font-size:12px;color:#aaa">
        Today: {rainfall['today_mm']}mm · Tomorrow: {rainfall['tomorrow_mm']}mm
    </div>
</div>"""


def get_sidebar_morth_html(district: str = 'Bengaluru Urban') -> str:
    """Returns styled HTML widget for the MoRTH death counter."""
    data = MORTH_FATALITIES_2022.get(district, MORTH_FATALITIES_2022['Bengaluru Urban'])
    return f"""
<div style="background:rgba(80,15,15,0.4);border:1px solid #5a1a1a;
border-radius:8px;padding:10px 14px;margin-bottom:12px">
    <div style="font-size:10px;color:#667;text-transform:uppercase;letter-spacing:.06em">
        MoRTH 2022 · {district}
    </div>
    <div style="font-size:24px;font-weight:700;color:#e05555;margin:4px 0">
        {data['fatalities']:,}
    </div>
    <div style="font-size:12px;color:#aa6666">
        Pedestrian deaths last year<br>
        <span style="color:#778">{data['injured']:,} injured · data.gov.in</span>
    </div>
</div>"""
