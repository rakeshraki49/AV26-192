"""PedSafe AI — Cinematic Smart City UI/UX"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from streamlit_folium import st_folium
import sys, os
import datetime

sys.path.insert(0, os.path.dirname(__file__))

from utils.data_generator import generate_intersection_data, apply_redesign, get_recommendations
from utils.map_builder import build_main_map, build_redesign_comparison_map
from utils.sustainability import compute_sustainability_gains, accessibility_grade, danger_narrative
from utils.street_view import (get_streetview_iframe, get_satellite_iframe, get_redesign_features,
                                fetch_mapillary_photo, get_future_image_path, get_missing_feature_labels)
from utils.street_vision_ai import (REDESIGN_FEATURES, STYLE_PRESETS, CITY_STYLES,
    analyze_uploaded_image, estimate_street_dimensions, build_redesign_prompt,
    generate_redesign, compute_redesign_metrics, img_bytes_to_b64_uri,
    resize_image_bytes, enhance_output_image, get_pipeline_diagram_html)
from utils.budget_estimator import (estimate_project_budget, format_inr, get_budget_pie_data,
                                     calculate_budget, calculate_social_roi)
from utils.blueprint_generator import (generate_blueprint_svg, generate_redesign_mermaid,
                                        generate_audit_mermaid, get_sdg_html)
from utils.geometry_optimizer import optimize_street_geometry, compute_urban_dna, check_nacto_compliance
from utils.state_manager import load_state, save_state
from utils.live_data import get_bengaluru_rainfall, get_flood_risk_modifier, get_sidebar_rainfall_html, get_sidebar_morth_html, MORTH_FATALITIES_2022
from utils.govt_letter import generate_govt_letter_pdf, BBMP_WARD_DATA
from models.risk_model import PedSafeModel
import streamlit.components.v1 as components
try:
    import pydeck as pdk
    PYDECK_AVAILABLE = True
except ImportError:
    PYDECK_AVAILABLE = False

st.set_page_config(page_title="PedSafe AI | City OS", page_icon="🌐", layout="wide", initial_sidebar_state="collapsed")

# ── Custom Cinematic CSS ───────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700&family=Inter:wght@300;400;600&family=JetBrains+Mono:wght@400;700&display=swap');
:root {
  --bg-color: #030712;
  --glass-bg: rgba(15, 23, 42, 0.6);
  --glass-border: rgba(0, 212, 255, 0.15);
  --neon-green: #00ff88;
  --electric-blue: #00d4ff;
  --alert-red: #ff3b5c;
  --text-main: #f0f9ff;
  --text-muted: #64748b;
}
html, body, [class*="css"] { font-family: 'Inter', sans-serif; background: var(--bg-color); color: var(--text-main); }
.stApp { background: radial-gradient(circle at 50% -20%, #0f172a 0%, #030712 100%); }

/* Typography */
h1, h2, h3 { font-family: 'Space Grotesk', sans-serif; text-transform: uppercase; letter-spacing: 1px; color: var(--text-main); }
.mono { font-family: 'JetBrains Mono', monospace; }

/* Glassmorphism Cards */
.glass-card {
  background: var(--glass-bg);
  backdrop-filter: blur(12px);
  border: 1px solid var(--glass-border);
  border-radius: 16px;
  padding: 24px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.4);
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
}
.glass-card::before {
  content: ''; position: absolute; top: 0; left: 0; right: 0; height: 2px;
  background: linear-gradient(90deg, transparent, var(--electric-blue), transparent);
  opacity: 0; transition: opacity 0.3s;
}
.glass-card:hover { transform: translateY(-3px); border-color: rgba(0, 212, 255, 0.4); }
.glass-card:hover::before { opacity: 1; }

/* Metrics */
.metric-value { font-family: 'Space Grotesk', sans-serif; font-size: 2.8rem; font-weight: 700; line-height: 1; margin: 8px 0; text-shadow: 0 0 15px rgba(255,255,255,0.2); }
.metric-label { font-size: 0.75rem; color: var(--text-muted); text-transform: uppercase; letter-spacing: 2px; font-weight: 600; }
.metric-green { color: var(--neon-green); text-shadow: 0 0 15px rgba(0,255,136,0.4); }
.metric-blue { color: var(--electric-blue); text-shadow: 0 0 15px rgba(0,212,255,0.4); }
.metric-red { color: var(--alert-red); text-shadow: 0 0 15px rgba(255,59,92,0.4); }

/* Header */
.top-nav { display: flex; justify-content: space-between; align-items: center; padding: 10px 20px; background: rgba(3,7,18,0.8); backdrop-filter: blur(10px); border-bottom: 1px solid var(--glass-border); margin-bottom: 20px; border-radius: 0 0 16px 16px;}
.logo { font-family: 'Space Grotesk', sans-serif; font-size: 1.5rem; font-weight: 700; display: flex; align-items: center; gap: 10px;}
.logo span { color: var(--neon-green); }
.live-badge { display: inline-flex; align-items: center; gap: 6px; padding: 4px 12px; background: rgba(0,255,136,0.1); border: 1px solid var(--neon-green); border-radius: 20px; font-size: 0.75rem; font-weight: 600; color: var(--neon-green); text-transform: uppercase; letter-spacing: 1px;}
.live-dot { width: 6px; height: 6px; background: var(--neon-green); border-radius: 50%; box-shadow: 0 0 8px var(--neon-green); animation: blink 1.5s infinite; }

/* Animations */
@keyframes blink { 0% { opacity: 1; } 50% { opacity: 0.4; } 100% { opacity: 1; } }
@keyframes float { 0% { transform: translateY(0px); } 50% { transform: translateY(-5px); } 100% { transform: translateY(0px); } }

/* Sidebar & Buttons */
[data-testid="stSidebar"] { background: rgba(3,7,18,0.9) !important; border-right: 1px solid var(--glass-border); backdrop-filter: blur(10px); }
.stButton button { width: 100%; background: linear-gradient(90deg, #0f172a, #1e293b); border: 1px solid var(--electric-blue); color: var(--text-main); font-family: 'Space Grotesk', sans-serif; text-transform: uppercase; letter-spacing: 1px; transition: all 0.3s ease; box-shadow: 0 0 15px rgba(0,212,255,0.1); }
.stButton button:hover { border-color: var(--neon-green); box-shadow: 0 0 20px rgba(0,255,136,0.3); color: var(--neon-green); }

/* Custom Scrollbar */
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: var(--bg-color); }
::-webkit-scrollbar-thumb { background: #1e293b; border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: var(--electric-blue); }
</style>
""", unsafe_allow_html=True)

# ── Session state init — FIX 2: persist state across refresh ──────────────────
@st.cache_resource(show_spinner=False)
def load_model_and_data():
    df = generate_intersection_data()
    model = PedSafeModel()
    model.train(df)
    df = model.predict_df(df)
    return df, model

df_raw, model = load_model_and_data()

if "df" not in st.session_state:
    saved = load_state()
    if saved is not None:
        # Re-run model predict to restore ai_label / ai_confidence columns
        try:
            saved = model.predict_df(saved)
        except Exception:
            pass
        st.session_state.df = saved
        st.toast("✓ Previous session restored", icon="💾")
    else:
        st.session_state.df = df_raw.copy()
if "redesigned_ids" not in st.session_state:
    st.session_state.redesigned_ids = set()

df = st.session_state.df

# ── Live data (cached, fetched once per hour) ─────────────────────────────────
rainfall = get_bengaluru_rainfall()

# ── Cinematic Header ───────────────────────────────────────────────────────────
now = datetime.datetime.now().strftime("%H:%M:%S | %d %b %Y")
st.markdown(f"""
<div class="top-nav">
    <div class="logo">🌐 PedSafe<span>AI</span></div>
    <div style="display:flex; gap: 20px; align-items: center;">
        <div class="live-badge"><div class="live-dot"></div> LIVE SYSTEM FEED</div>
        <div class="mono" style="color:var(--electric-blue); font-size:0.85rem;">SYS_TIME: {now}</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ── Sidebar Navigation ─────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("<h2 style='color:#00d4ff'>MODULE SELECT</h2>", unsafe_allow_html=True)
    page = st.radio("Navigation", [
        "🌐 City OS (Map)", "🔍 Intersection Intel", "⚡ AI Redesign Simulator",
        "🏙️ 3D Street Visualizer", "📐 Geometry Optimizer", "🏗️ Blueprint Generator",
        "🛣️ Street Vision AI", "🌱 2030 Future Vision", "📊 Analytics Hub",
        "🏦 Budget Prioritiser",
    ], label_visibility="collapsed")
    st.divider()

    # Global Controls
    st.markdown("<div style='color:#64748b; font-size:0.75rem; font-weight:700; letter-spacing:1px; margin-bottom:10px;'>SYSTEM OVERRIDES</div>", unsafe_allow_html=True)
    risk_filter = st.selectbox("THREAT FILTER", ["ALL", "HIGH RISK", "MEDIUM RISK", "LOW RISK"])
    show_heat   = st.toggle("ENABLE HEATMAP", False)

    st.divider()
    st.markdown("<div style='color:#64748b; font-size:0.75rem; font-weight:700; letter-spacing:1px; margin-bottom:10px;'>NETWORK STATUS</div>", unsafe_allow_html=True)
    high  = len(df[df["danger_score"] >= 7])
    st.markdown(f"<div class='mono' style='color:#ff3b5c; margin-bottom:5px'>CRITICAL NODES: {high}</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='mono' style='color:#00ff88;'>OPTIMIZED: {len(st.session_state.redesigned_ids)}</div>", unsafe_allow_html=True)

    # ── FEATURE 1: Live Rainfall + MoRTH widgets ──────────────────────────────
    st.divider()
    st.markdown(get_sidebar_rainfall_html(rainfall), unsafe_allow_html=True)
    st.markdown(get_sidebar_morth_html('Bengaluru Urban'), unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════════════
# MODULE 1 — CITY OS (COMMAND CENTER)
# ════════════════════════════════════════════════════════════════════════════════
if "City OS" in page:
    # ── PREMIUM UI/UX HEADER ────────────────────────────────────────────
    st.markdown("""
<div style="background: linear-gradient(135deg, rgba(0,212,255,0.06) 0%, rgba(124,58,237,0.06) 100%);
            border: 1px solid rgba(0,212,255,0.2); border-radius: 16px; padding: 32px; margin-bottom: 32px;
            box-shadow: 0 12px 40px rgba(0,0,0,0.3); backdrop-filter: blur(12px); position: relative; overflow: hidden; display: flex; align-items: center; justify-content: space-between;">
  <div style="position: absolute; top: -50%; right: -10%; width: 50%; height: 200%; 
              background: radial-gradient(circle, rgba(0,212,255,0.1) 0%, transparent 70%); transform: rotate(30deg);"></div>
  <div style="position: relative; z-index: 1; flex: 1;">
    <div style="display:flex; align-items: center; gap: 12px; margin-bottom: 12px;">
      <span style="background: rgba(0,212,255,0.15); border: 1px solid rgba(0,212,255,0.4); color: #00d4ff; 
                   padding: 6px 14px; border-radius: 30px; font-size: 0.65rem; font-weight: 800; letter-spacing: 2px; text-transform: uppercase;">
        <span style="display:inline-block; width:6px; height:6px; background:#00ff88; border-radius:50%; margin-right:6px; box-shadow:0 0 8px #00ff88; animation: pulse 2s infinite;"></span>
        Global Dashboard
      </span>
      <span style="color: #64748b; font-size: 0.8rem; letter-spacing: 2px; text-transform: uppercase; font-weight: 700;">Command Center</span>
    </div>
    <h1 style="margin: 0 0 12px 0; padding: 0; font-family: 'Space Grotesk', sans-serif; font-size: 2.5rem; font-weight: 900; letter-spacing: -1px; line-height: 1.1;">
      <span style="color: #fff; text-shadow: 0 0 20px rgba(255,255,255,0.1);">Urban Mobility<br></span>
      <span style="background: linear-gradient(90deg, #00d4ff, #a78bfa); -webkit-background-clip: text; -webkit-text-fill-color: transparent;"> Command Center</span>
    </h1>
    <div style="color: #cbd5e1; font-size: 1rem; font-weight: 400; line-height: 1.6; max-width: 90%; margin-bottom: 0;">
      Real-time city-wide telemetry, AI threat analysis, and automated risk detection across the urban network.
    </div>
  </div>
</div>
""", unsafe_allow_html=True)
    
    # KPI row
    c1,c2,c3,c4,c5 = st.columns(5)
    avg_danger = df["danger_score"].mean()
    avg_access = df["accessibility_score"].mean()
    avg_sustain= df["sustainability_score"].mean()
    avg_walk   = df["walkability_index"].mean()
    total_carbon = df["carbon_baseline"].sum()

    color_d = "#ff3b5c" if avg_danger>6 else "#00d4ff"
    
    c1.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(255,59,92,0.2); padding:16px; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.2); text-align:center;"><div class="metric-label" style="color:#94a3b8; font-size:0.7rem; margin-bottom:6px;">NETWORK CRITICALITY</div><div class="mono" style="color:{color_d}; font-size:2rem; font-weight:800; text-shadow:0 0 10px {color_d}44;">{avg_danger:.1f}</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,212,255,0.2); padding:16px; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.2); text-align:center;"><div class="metric-label" style="color:#94a3b8; font-size:0.7rem; margin-bottom:6px;">SYS ACCESSIBILITY</div><div class="mono" style="color:#00d4ff; font-size:2rem; font-weight:800; text-shadow:0 0 10px rgba(0,212,255,0.3);">{avg_access:.0f}</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,255,136,0.2); padding:16px; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.2); text-align:center;"><div class="metric-label" style="color:#94a3b8; font-size:0.7rem; margin-bottom:6px;">ECO-SCORE</div><div class="mono" style="color:#00ff88; font-size:2rem; font-weight:800; text-shadow:0 0 10px rgba(0,255,136,0.3);">{avg_sustain:.0f}</div></div>', unsafe_allow_html=True)
    c4.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(167,139,250,0.2); padding:16px; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.2); text-align:center;"><div class="metric-label" style="color:#94a3b8; font-size:0.7rem; margin-bottom:6px;">WALKABILITY INDEX</div><div class="mono" style="color:#a78bfa; font-size:2rem; font-weight:800; text-shadow:0 0 10px rgba(167,139,250,0.3);">{avg_walk:.0f}</div></div>', unsafe_allow_html=True)
    c5.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(245,158,11,0.2); padding:16px; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.2); text-align:center;"><div class="metric-label" style="color:#94a3b8; font-size:0.7rem; margin-bottom:6px;">CARBON/DAY (t)</div><div class="mono" style="color:#f59e0b; font-size:2rem; font-weight:800; text-shadow:0 0 10px rgba(245,158,11,0.3);">{total_carbon/1000:.1f}</div></div>', unsafe_allow_html=True)

    st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:30px 0;'>", unsafe_allow_html=True)
    
    # Map & Right Panel
    col_map, col_ai = st.columns([7, 3])

    with col_map:
        st.markdown("<div class='metric-label' style='margin-bottom:12px; color:#00d4ff;'>📍 LIVE SENSOR MAP (BENGALURU)</div>", unsafe_allow_html=True)

        # FIX 3 — PyDeck map with flood-risk-adjusted danger scores
        flood_mod = get_flood_risk_modifier(rainfall)
        df_map = df.copy()
        df_map['display_danger'] = df_map['danger_score'].copy()
        high_flood_mask = df_map.get('flood_risk', 'MEDIUM') == 'HIGH' if 'flood_risk' in df_map.columns else pd.Series(False, index=df_map.index)
        df_map.loc[high_flood_mask, 'display_danger'] = (df_map.loc[high_flood_mask, 'danger_score'] * flood_mod).clip(0, 10)

        def _danger_color(s):
            if s >= 7: return [220, 50, 50, 210]
            if s >= 4.5: return [220, 150, 50, 210]
            return [50, 200, 100, 210]

        df_map['color']  = df_map['display_danger'].apply(_danger_color)
        df_map['radius'] = df_map['display_danger'] * 25 + 80

        if PYDECK_AVAILABLE:
            layers = [pdk.Layer(
                'ScatterplotLayer',
                data=df_map,
                get_position='[lon, lat]',
                get_fill_color='color',
                get_radius='radius',
                pickable=True,
                auto_highlight=True,
            )]
            if show_heat:
                layers.append(pdk.Layer(
                    'HeatmapLayer',
                    data=df_map,
                    get_position='[lon, lat]',
                    get_weight='display_danger',
                    radiusPixels=60,
                    intensity=1.5,
                    threshold=0.1,
                ))
            view = pdk.ViewState(latitude=12.9716, longitude=77.5946, zoom=11.5, pitch=0)
            st.pydeck_chart(pdk.Deck(
                layers=layers,
                initial_view_state=view,
                map_provider='carto',
                map_style='dark',
                tooltip={
                    'html': '<b>{name}</b><br>Danger: {danger_score}/10<br>Walkability: {walkability_index}/100',
                    'style': {'backgroundColor': '#0a1a0f', 'color': '#6ed89a', 'fontSize': '12px'},
                },
            ), use_container_width=True, height=500)
        else:
            m = build_main_map(df, filter_risk=risk_filter, show_heatmap=show_heat)
            st_folium(m, width=None, height=620, returned_objects=[])


    with col_ai:
        st.markdown("<div class='metric-label' style='margin-bottom:12px; color:#ff3b5c;'>🚨 AI THREAT ANALYSIS</div>", unsafe_allow_html=True)
        # Select most dangerous
        worst = df.sort_values("danger_score", ascending=False).iloc[0]
        
        st.markdown(f"""
        <div style="background:rgba(3,7,18,0.8); border:1px solid rgba(255,59,92,0.4); border-radius:12px; padding:20px; box-shadow:0 8px 32px rgba(255,59,92,0.15); margin-bottom:24px; position:relative; overflow:hidden;">
            <div style="position:absolute; top:0; left:0; width:4px; height:100%; background:#ff3b5c; box-shadow:0 0 15px #ff3b5c;"></div>
            <div class="metric-label" style="color:#ff3b5c; letter-spacing:2px; font-size:0.7rem; margin-bottom:8px;">PRIORITY NODE IDENTIFIED</div>
            <div style="font-family:'Space Grotesk',sans-serif; font-size:1.3rem; font-weight:800; color:#fff; line-height:1.2; margin-bottom:12px;">{worst['name']}</div>
            <div style="display:flex; align-items:baseline; gap:8px; margin-bottom:12px;">
                <span style="color:#94a3b8; font-size:0.8rem; font-weight:700;">CRITICALITY:</span>
                <span class="mono" style="color:#ff3b5c; font-size:1.8rem; font-weight:900; text-shadow:0 0 10px rgba(255,59,92,0.4);">{worst['danger_score']}/10</span>
            </div>
            <div style="font-size:0.85rem; color:#cbd5e1; margin-bottom:16px; background:rgba(255,255,255,0.03); padding:8px 12px; border-radius:6px;">
                Model Confidence: <span style="color:#00d4ff; font-weight:700;">{worst['ai_confidence']}%</span>
            </div>
            <div style="color:#94a3b8; font-size:0.8rem; font-weight:700; margin-bottom:8px; text-transform:uppercase;">Identified Factors:</div>
            <ul style="color:#e2e8f0; font-size:0.85rem; padding-left:16px; margin-bottom:0; line-height:1.6;">
                <li>High Vehicle Speed (<span style="color:#f59e0b">{worst['vehicle_speed']} km/h</span>)</li>
                <li><span style="color:#ff3b5c">{worst['accident_history']}</span> accidents recorded</li>
                <li>Critical Missing Infrastructure</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<div class='metric-label' style='margin-bottom:12px; color:#a78bfa;'>📊 NODE LEADERBOARD</div>", unsafe_allow_html=True)
        tdf = df[["name","danger_score","ai_label"]].sort_values("danger_score", ascending=False).head(8)
        
        html_table = "<div style='background:rgba(3,7,18,0.6); border:1px solid rgba(255,255,255,0.1); border-radius:12px; overflow:hidden;'><table style='width:100%; border-collapse:collapse; font-size:0.85rem;'>"
        for _, r in tdf.iterrows():
            col = "#ff3b5c" if r["danger_score"]>=7 else "#f59e0b" if r["danger_score"]>=4.5 else "#00ff88"
            html_table += f"<tr style='border-bottom:1px solid rgba(255,255,255,0.05);'><td style='padding:12px 16px; color:#cbd5e1;'>{r['name']}</td><td class='mono' style='padding:12px 16px; text-align:right; color:{col}; font-weight:800;'>{r['danger_score']}</td></tr>"
        html_table += "</table></div>"
        st.markdown(html_table, unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════════
# MODULE 2 — INTERSECTION INTEL
# ════════════════════════════════════════════════════════════════════════════════
elif "Intersection" in page:
    # ── PREMIUM UI/UX HEADER ────────────────────────────────────────────
    st.markdown("""
<div style="background: linear-gradient(135deg, rgba(0,255,136,0.06) 0%, rgba(0,212,255,0.06) 100%);
            border: 1px solid rgba(0,255,136,0.2); border-radius: 16px; padding: 32px; margin-bottom: 32px;
            box-shadow: 0 12px 40px rgba(0,0,0,0.3); backdrop-filter: blur(12px); position: relative; overflow: hidden; display: flex; align-items: center; justify-content: space-between;">
  <div style="position: absolute; top: -50%; left: -10%; width: 50%; height: 200%; 
              background: radial-gradient(circle, rgba(0,255,136,0.1) 0%, transparent 70%); transform: rotate(30deg);"></div>
  <div style="position: relative; z-index: 1; flex: 1;">
    <div style="display:flex; align-items: center; gap: 12px; margin-bottom: 12px;">
      <span style="background: rgba(0,255,136,0.15); border: 1px solid rgba(0,255,136,0.4); color: #00ff88; 
                   padding: 6px 14px; border-radius: 30px; font-size: 0.65rem; font-weight: 800; letter-spacing: 2px; text-transform: uppercase;">
        <span style="display:inline-block; width:6px; height:6px; background:#00d4ff; border-radius:50%; margin-right:6px; box-shadow:0 0 8px #00d4ff; animation: pulse 2s infinite;"></span>
        Diagnostics
      </span>
      <span style="color: #64748b; font-size: 0.8rem; letter-spacing: 2px; text-transform: uppercase; font-weight: 700;">Intersection Intel</span>
    </div>
    <h1 style="margin: 0 0 12px 0; padding: 0; font-family: 'Space Grotesk', sans-serif; font-size: 2.5rem; font-weight: 900; letter-spacing: -1px; line-height: 1.1;">
      <span style="color: #fff; text-shadow: 0 0 20px rgba(255,255,255,0.1);">Node Deep-Dive<br></span>
      <span style="background: linear-gradient(90deg, #00ff88, #00d4ff); -webkit-background-clip: text; -webkit-text-fill-color: transparent;"> Analysis Engine</span>
    </h1>
    <div style="color: #cbd5e1; font-size: 1rem; font-weight: 400; line-height: 1.6; max-width: 90%; margin-bottom: 0;">
      Granular AI diagnostics, SHAP feature attribution, and sensor-based infrastructure telemetry for isolated network nodes.
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

    names = df["name"].tolist()
    st.markdown("<div style='color:#00ff88; font-weight:700; margin-bottom:8px; font-size:0.85rem; letter-spacing:1px; font-family:\"Space Grotesk\",sans-serif;'>🎯 SELECT TARGET NODE</div>", unsafe_allow_html=True)
    sel = st.selectbox("", names, label_visibility="collapsed")
    row = df[df["name"] == sel].iloc[0]

    st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:30px 0;'>", unsafe_allow_html=True)

    c1,c2,c3,c4 = st.columns(4)
    color_c = "#ff3b5c" if row["danger_score"]>=7 else "#f59e0b" if row["danger_score"]>=4.5 else "#00ff88"
    c1.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid {color_c}44; padding:16px; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.2); text-align:center;"><div class="metric-label" style="color:#94a3b8; font-size:0.7rem; margin-bottom:6px;">CRITICALITY SCORE</div><div class="mono" style="color:{color_c}; font-size:2rem; font-weight:800; text-shadow:0 0 10px {color_c}44;">{row["danger_score"]}</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,212,255,0.2); padding:16px; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.2); text-align:center;"><div class="metric-label" style="color:#94a3b8; font-size:0.7rem; margin-bottom:6px;">ACCESSIBILITY</div><div class="mono" style="color:#00d4ff; font-size:2rem; font-weight:800; text-shadow:0 0 10px rgba(0,212,255,0.3);">{row["accessibility_score"]}</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,255,136,0.2); padding:16px; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.2); text-align:center;"><div class="metric-label" style="color:#94a3b8; font-size:0.7rem; margin-bottom:6px;">SUSTAINABILITY</div><div class="mono" style="color:#00ff88; font-size:2rem; font-weight:800; text-shadow:0 0 10px rgba(0,255,136,0.3);">{row["sustainability_score"]}</div></div>', unsafe_allow_html=True)
    c4.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(124,58,237,0.2); padding:16px; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.2); text-align:center;"><div class="metric-label" style="color:#94a3b8; font-size:0.7rem; margin-bottom:6px;">WALKABILITY</div><div class="mono" style="color:#a78bfa; font-size:2rem; font-weight:800; text-shadow:0 0 10px rgba(124,58,237,0.3);">{row["walkability_index"]:.0f}</div></div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    col_ai, col_inf = st.columns(2)

    with col_ai:
        st.markdown("<div class='metric-label' style='margin-bottom:12px; color:#00d4ff;'>🧠 EXPLAINABLE AI DIAGNOSTICS</div>", unsafe_allow_html=True)
        pred = model.predict_row(row)
        
        st.markdown(f"""
        <div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,212,255,0.2); border-radius:12px; padding:20px; margin-bottom:24px; box-shadow:0 8px 32px rgba(0,0,0,0.2);">
            <div style="font-size:0.85rem; color:#00d4ff; font-weight:700; margin-bottom:16px; display:flex; justify-content:space-between; text-transform:uppercase; letter-spacing:1px;">
                <span>MODEL INFERENCE: <span style="color:{pred['color']}; text-shadow:0 0 10px {pred['color']}44;">{pred['label_str']}</span></span>
                <span>CONFIDENCE: <span style="color:#00d4ff;">{pred['confidence']}%</span></span>
            </div>
            <div style="background:rgba(0,0,0,0.4); padding:16px; border-radius:8px; border-left: 4px solid {pred['color']};">
        """, unsafe_allow_html=True)
        
        reasons = danger_narrative(row.to_dict())
        for r2 in reasons:
            st.markdown(f"""
            <div style='display:flex; align-items:flex-start; gap:10px; margin-bottom:8px;'>
                <span style='color:{pred['color']}; font-size:1rem;'>▹</span>
                <span style='font-size:0.9rem; color:#cbd5e1; line-height:1.4;'>{r2}</span>
            </div>
            """, unsafe_allow_html=True)
        st.markdown("</div></div>", unsafe_allow_html=True)

        st.markdown("<div class='metric-label' style='margin-bottom:12px; color:#a78bfa;'>📊 SHAP FEATURE ATTRIBUTION</div>", unsafe_allow_html=True)
        top = list(pred["contributions"].items())[:5]
        contrib_df = pd.DataFrame(top, columns=["Feature","Impact"])
        contrib_df["Impact"] = contrib_df["Impact"].abs()
        fig = px.bar(contrib_df, x="Impact", y="Feature", orientation="h",
                     color="Impact", color_continuous_scale=["#00d4ff","#7c3aed","#ff3b5c"],
                     template="plotly_dark")
        fig.update_layout(height=280, margin=dict(l=0,r=0,t=10,b=0),
                          paper_bgcolor="rgba(3,7,18,0.6)", plot_bgcolor="rgba(0,0,0,0)",
                          font=dict(family="Inter", color="#94a3b8"),
                          xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)"),
                          yaxis=dict(showgrid=False))
        # Wrap chart in a card
        st.markdown('<div style="border:1px solid rgba(124,58,237,0.2); border-radius:12px; overflow:hidden; box-shadow:0 8px 32px rgba(0,0,0,0.2);">', unsafe_allow_html=True)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col_inf:
        st.markdown("<div class='metric-label' style='margin-bottom:12px; color:#00ff88;'>📡 INFRASTRUCTURE TELEMETRY</div>", unsafe_allow_html=True)
        infra = {
            "Footpath":    ("ACTIVE" if row["has_footpath"] else "OFFLINE", "#00ff88" if row["has_footpath"] else "#ff3b5c"),
            "Crossing":    ("ACTIVE" if row["has_crossing"] else "OFFLINE", "#00ff88" if row["has_crossing"] else "#ff3b5c"),
            "Signals":     ("ACTIVE" if row["has_signals"]  else "OFFLINE", "#00ff88" if row["has_signals"] else "#ff3b5c"),
            "Lighting":    ("ACTIVE" if row["has_lighting"] else "OFFLINE", "#00ff88" if row["has_lighting"] else "#ff3b5c"),
            "Univ. Ramp":  ("ACTIVE" if row["has_ramp"]     else "OFFLINE", "#00ff88" if row["has_ramp"] else "#ff3b5c"),
            "Tactile Nav": ("ACTIVE" if row["has_tactile"]  else "OFFLINE", "#00ff88" if row["has_tactile"] else "#ff3b5c"),
        }
        
        html_grid = "<div style='background:rgba(3,7,18,0.6); border:1px solid rgba(0,255,136,0.2); border-radius:12px; padding:20px; box-shadow:0 8px 32px rgba(0,0,0,0.2); margin-bottom:24px;'><div style='display:grid; grid-template-columns: 1fr 1fr; gap:16px;'>"
        for k, (v, color) in infra.items():
            html_grid += f"""
<div style='background:rgba(0,0,0,0.4); padding:14px; border-radius:8px; display:flex; justify-content:space-between; align-items:center; border:1px solid rgba(255,255,255,0.05);'>
<span style='color:#94a3b8; font-size:0.8rem; text-transform:uppercase; font-weight:700;'>{k}</span>
<span class='mono' style='color:{color}; font-size:0.85rem; font-weight:800; text-shadow:0 0 10px {color}44;'>{v}</span>
</div>
"""
        html_grid += "</div>"
        
        # Add physics metrics
        html_grid += f"""
<div style='margin-top:24px; border-top:1px solid rgba(255,255,255,0.1); padding-top:20px; display:grid; grid-template-columns: 1fr 1fr 1fr; gap:16px;'>
<div style='text-align:center;'><div style='color:#64748b; font-size:0.7rem; font-weight:700; margin-bottom:4px;'>SPEED (km/h)</div><div class='mono' style='color:#f0f9ff; font-size:1.4rem; font-weight:800;'>{row['vehicle_speed']}</div></div>
<div style='text-align:center;'><div style='color:#64748b; font-size:0.7rem; font-weight:700; margin-bottom:4px;'>WIDTH (m)</div><div class='mono' style='color:#f0f9ff; font-size:1.4rem; font-weight:800;'>{row['road_width']}</div></div>
<div style='text-align:center;'><div style='color:#64748b; font-size:0.7rem; font-weight:700; margin-bottom:4px;'>GREEN COVER</div><div class='mono' style='color:#00ff88; font-size:1.4rem; font-weight:800;'>{row['green_cover_pct']}%</div></div>
</div>
</div>
"""
        st.markdown(html_grid, unsafe_allow_html=True)
        
        st.markdown("<div class='metric-label' style='margin-bottom:12px; color:#f59e0b;'>🎯 AI OPTIMIZATION TARGETS</div>", unsafe_allow_html=True)
        recs = get_recommendations(row)[:2]
        for rec in recs:
            st.markdown(f"""
            <div style="background:rgba(3,7,18,0.6); border:1px solid rgba(245,158,11,0.2); border-radius:12px; padding:16px; margin-bottom:12px; display:flex; align-items:flex-start; gap:16px; box-shadow:0 8px 24px rgba(0,0,0,0.15);">
                <div style="font-size:1.8rem; background:rgba(245,158,11,0.1); width:48px; height:48px; display:flex; align-items:center; justify-content:center; border-radius:50%; border:1px solid rgba(245,158,11,0.3);">{rec['icon']}</div>
                <div style="flex:1;">
                    <div style="color:#f59e0b; font-weight:800; font-size:0.9rem; text-transform:uppercase; letter-spacing:1px;">{rec['title']}</div>
                    <div style="color:#cbd5e1; font-size:0.85rem; margin-top:6px; line-height:1.4;">{rec['desc']}</div>
                    <div style="margin-top:10px; font-size:0.7rem;">
                        <span style="background:rgba(0,255,136,0.1); color:#00ff88; font-weight:700; padding:4px 8px; border-radius:6px; border:1px solid rgba(0,255,136,0.3);">{rec['sdg']}</span>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)



# ════════════════════════════════════════════════════════════════════════════════
# MODULE 3 — REDESIGN SIMULATOR
# ════════════════════════════════════════════════════════════════════════════════
elif "Redesign" in page:
    # ── PREMIUM UI/UX HEADER ────────────────────────────────────────────
    st.markdown("""
<div style="background: linear-gradient(135deg, rgba(167,139,250,0.06) 0%, rgba(0,212,255,0.06) 100%);
            border: 1px solid rgba(167,139,250,0.2); border-radius: 16px; padding: 32px; margin-bottom: 32px;
            box-shadow: 0 12px 40px rgba(0,0,0,0.3); backdrop-filter: blur(12px); position: relative; overflow: hidden; display: flex; align-items: center; justify-content: space-between;">
  <div style="position: absolute; top: -50%; left: -10%; width: 50%; height: 200%; 
              background: radial-gradient(circle, rgba(167,139,250,0.1) 0%, transparent 70%); transform: rotate(30deg);"></div>
  <div style="position: relative; z-index: 1; flex: 1;">
    <div style="display:flex; align-items: center; gap: 12px; margin-bottom: 12px;">
      <span style="background: rgba(167,139,250,0.15); border: 1px solid rgba(167,139,250,0.4); color: #a78bfa; 
                   padding: 6px 14px; border-radius: 30px; font-size: 0.65rem; font-weight: 800; letter-spacing: 2px; text-transform: uppercase;">
        <span style="display:inline-block; width:6px; height:6px; background:#00d4ff; border-radius:50%; margin-right:6px; box-shadow:0 0 8px #00d4ff; animation: pulse 2s infinite;"></span>
        Digital Twin
      </span>
      <span style="color: #64748b; font-size: 0.8rem; letter-spacing: 2px; text-transform: uppercase; font-weight: 700;">AI Redesign Simulator</span>
    </div>
    <h1 style="margin: 0 0 12px 0; padding: 0; font-family: 'Space Grotesk', sans-serif; font-size: 2.5rem; font-weight: 900; letter-spacing: -1px; line-height: 1.1;">
      <span style="color: #fff; text-shadow: 0 0 20px rgba(255,255,255,0.1);">Sustainable<br></span>
      <span style="background: linear-gradient(90deg, #a78bfa, #00d4ff); -webkit-background-clip: text; -webkit-text-fill-color: transparent;"> Redesign Engine</span>
    </h1>
    <div style="color: #cbd5e1; font-size: 1rem; font-weight: 400; line-height: 1.6; max-width: 90%; margin-bottom: 0;">
      Simulate automated infrastructure interventions and project long-term sustainability gains using digital twin models.
    </div>
  </div>
</div>
""", unsafe_allow_html=True)
    
    names = df["name"].tolist()
    st.markdown("<div style='color:#a78bfa; font-weight:700; margin-bottom:8px; font-size:0.85rem; letter-spacing:1px; font-family:\"Space Grotesk\",sans-serif;'>🎯 SELECT TARGET NODE FOR OPTIMIZATION</div>", unsafe_allow_html=True)
    sel = st.selectbox("", names, label_visibility="collapsed")
    row = df[df["name"] == sel].iloc[0]

    st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:30px 0;'>", unsafe_allow_html=True)

    colb, cola = st.columns(2)
    with colb:
        st.markdown("<div class='metric-label' style='margin-bottom:12px; color:#ff3b5c;'>🚨 CURRENT STATE TELEMETRY</div>", unsafe_allow_html=True)
        st.markdown(f"""
<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(255,59,92,0.3); border-radius:16px; padding:24px; box-shadow:0 8px 32px rgba(0,0,0,0.2);">
<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; border-bottom:1px solid rgba(255,255,255,0.05); padding-bottom:16px;">
<span style="color:#94a3b8; font-size:0.85rem; font-weight:700; letter-spacing:1px;">CRITICALITY</span>
<span class="mono" style="color:#ff3b5c; font-size:1.6rem; font-weight:800; text-shadow:0 0 10px rgba(255,59,92,0.4);">{row['danger_score']}</span>
</div>
<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; border-bottom:1px solid rgba(255,255,255,0.05); padding-bottom:16px;">
<span style="color:#94a3b8; font-size:0.85rem; font-weight:700; letter-spacing:1px;">ACCESSIBILITY</span>
<span class="mono" style="color:#00d4ff; font-size:1.6rem; font-weight:800;">{row['accessibility_score']}</span>
</div>
<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; border-bottom:1px solid rgba(255,255,255,0.05); padding-bottom:16px;">
<span style="color:#94a3b8; font-size:0.85rem; font-weight:700; letter-spacing:1px;">SUSTAINABILITY</span>
<span class="mono" style="color:#00ff88; font-size:1.6rem; font-weight:800;">{row['sustainability_score']}</span>
</div>
<div style="display:flex; justify-content:space-between; align-items:center;">
<span style="color:#94a3b8; font-size:0.85rem; font-weight:700; letter-spacing:1px;">CARBON (kg/day)</span>
<span class="mono" style="color:#f59e0b; font-size:1.6rem; font-weight:800;">{row['carbon_baseline']}</span>
</div>
</div>
""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    
    # Custom CSS for the button to make it look premium
    st.markdown("""
    <style>
    div.stButton > button:first-child {
        background: linear-gradient(90deg, #7c3aed, #00d4ff);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 12px 24px;
        font-weight: 800;
        letter-spacing: 1px;
        box-shadow: 0 4px 15px rgba(124,58,237,0.4);
        transition: all 0.3s ease;
        width: 100%;
        text-transform: uppercase;
    }
    div.stButton > button:first-child:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(0,212,255,0.6);
        border: none;
        color: white;
    }
    </style>
    """, unsafe_allow_html=True)

    if st.button("▶ INITIALIZE AI REDESIGN PROTOCOL", type="primary"):
        with st.spinner("Executing optimization algorithms..."):
            after = apply_redesign(row)
            gains = compute_sustainability_gains(row.to_dict(), after)
            st.session_state.redesigned_ids.add(int(row["id"]))
            st.session_state[f"after_{row['id']}"] = after
            st.session_state[f"gains_{row['id']}"] = gains
            # FIX 2: persist state so redesigns survive browser refresh
            save_state(st.session_state.df)
            st.success("Redesign deployed and saved!")

    if f"after_{row['id']}" in st.session_state:
        after = st.session_state[f"after_{row['id']}"]
        gains = st.session_state[f"gains_{row['id']}"]

        # ── FEATURE 2 + 3: BBMP PDF + Social ROI (after redesign) ────────────
        st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:30px 0;'>", unsafe_allow_html=True)
        pdf_col, roi_col = st.columns([1, 2])

        with pdf_col:
            st.markdown("<div class='metric-label' style='color:#a78bfa; margin-bottom:8px;'>📨 SUBMIT TO GOVERNMENT</div>", unsafe_allow_html=True)
            st.caption("Generate a formal complaint letter to the BBMP Ward")
            recs_for_pdf = [r['title'] for r in get_recommendations(row)[:6]]
            # Estimate budget for PDF
            _geom = {'footpath_width': 2.5, 'cycle_lane_width': 2.0, 'green_buffer_width': 1.5,
                     'vehicle_lanes': max(2, int(row.get('num_lanes', 4)) - 1), 'lane_width': 3.0}
            _budget_pdf = calculate_budget(800, _geom)
            pdf_bytes = generate_govt_letter_pdf(
                location=sel,
                danger_score=float(row['danger_score']),
                walkability=float(row['walkability_index']),
                applied_fixes=recs_for_pdf,
                total_cost=_budget_pdf['total'] / 10_000_000,
                notes=str(row.get('notes', '')),
            )
            ward_info = BBMP_WARD_DATA.get(sel, BBMP_WARD_DATA['default'])
            st.download_button(
                label="⬇ Download BBMP Complaint Letter (PDF)",
                data=pdf_bytes,
                file_name=f"PedSafe_BBMP_{sel.replace(' ', '_')}.pdf",
                mime="application/pdf",
                type="primary",
            )
            st.success(f"Ward {ward_info['ward']} · {ward_info['zone']} Zone")

        with roi_col:
            st.markdown("<div class='metric-label' style='color:#00ff88; margin-bottom:8px;'>📊 SOCIAL RETURN ON INVESTMENT</div>", unsafe_allow_html=True)
            roi = calculate_social_roi(
                before_danger=float(row['danger_score']),
                after_danger=float(after['redesigned_danger']),
                street_length_km=0.8,
                total_cost_inr=_budget_pdf['total'],
            )
            r1, r2, r3 = st.columns(3)
            r1.metric("Injuries Prevented/Year", f"~{roi['injuries_prevented_per_year']}", help="MoRTH 2022 Bengaluru accident rate")
            r2.metric("Economic Value (20yr)", f"₹{roi['total_economic_value_inr']/10_000_000:.1f} Cr", help="NITI Aayog DALY methodology · ₹2.5L per DALY")
            r3.metric("Government ROI", f"{roi['roi_ratio']}×", delta="per ₹1 invested", help="Social value ÷ infrastructure cost over 20 years")
            st.caption(f"_{roi['methodology']}_")

        st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:20px 0;'>", unsafe_allow_html=True)


        with cola:
            st.markdown("<div class='metric-label' style='margin-bottom:12px; color:#00ff88;'>✨ OPTIMIZED STATE (PROJECTED)</div>", unsafe_allow_html=True)
            st.markdown(f"""
<div style="background:rgba(3,7,18,0.8); border:1px solid rgba(0,255,136,0.4); border-radius:16px; padding:24px; box-shadow:0 8px 40px rgba(0,255,136,0.15); position:relative; overflow:hidden;">
<div style="position:absolute; top:0; left:0; width:4px; height:100%; background:#00ff88; box-shadow:0 0 15px #00ff88;"></div>

<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; border-bottom:1px solid rgba(255,255,255,0.05); padding-bottom:16px;">
<span style="color:#94a3b8; font-size:0.85rem; font-weight:700; letter-spacing:1px;">CRITICALITY</span>
<div style="display:flex; align-items:center; gap:12px;">
<span class="mono" style="color:#00ff88; font-size:1.6rem; font-weight:800; text-shadow:0 0 10px rgba(0,255,136,0.4);">{after['redesigned_danger']}</span>
<span style="font-size:0.85rem; font-weight:800; color:#00ff88; background:rgba(0,255,136,0.15); padding:4px 8px; border-radius:6px;">-{after['danger_reduction']}</span>
</div>
</div>
<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; border-bottom:1px solid rgba(255,255,255,0.05); padding-bottom:16px;">
<span style="color:#94a3b8; font-size:0.85rem; font-weight:700; letter-spacing:1px;">ACCESSIBILITY</span>
<div style="display:flex; align-items:center; gap:12px;">
<span class="mono" style="color:#00d4ff; font-size:1.6rem; font-weight:800;">{after['redesigned_accessibility']}</span>
<span style="font-size:0.85rem; font-weight:800; color:#00d4ff; background:rgba(0,212,255,0.15); padding:4px 8px; border-radius:6px;">+{after['accessibility_gain']}</span>
</div>
</div>
<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; border-bottom:1px solid rgba(255,255,255,0.05); padding-bottom:16px;">
<span style="color:#94a3b8; font-size:0.85rem; font-weight:700; letter-spacing:1px;">SUSTAINABILITY</span>
<div style="display:flex; align-items:center; gap:12px;">
<span class="mono" style="color:#00ff88; font-size:1.6rem; font-weight:800;">{after['redesigned_sustainability']}</span>
<span style="font-size:0.85rem; font-weight:800; color:#00ff88; background:rgba(0,255,136,0.15); padding:4px 8px; border-radius:6px;">+{after['sustainability_gain']}</span>
</div>
</div>
<div style="display:flex; justify-content:space-between; align-items:center;">
<span style="color:#94a3b8; font-size:0.85rem; font-weight:700; letter-spacing:1px;">CARBON (kg/day)</span>
<div style="display:flex; align-items:center; gap:12px;">
<span class="mono" style="color:#00ff88; font-size:1.6rem; font-weight:800;">{after['redesigned_carbon']}</span>
<span style="font-size:0.85rem; font-weight:800; color:#00ff88; background:rgba(0,255,136,0.15); padding:4px 8px; border-radius:6px;">-{after['carbon_saved_per_day']}</span>
</div>
</div>
</div>
""", unsafe_allow_html=True)

        st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:40px 0;'>", unsafe_allow_html=True)
        
        c1, c2 = st.columns([6, 4])
        with c1:
            st.markdown("<div class='metric-label' style='margin-bottom:12px; color:#00d4ff;'>🗺️ SPATIAL COMPARISON (TWIN OVERLAY)</div>", unsafe_allow_html=True)
            comp_map = build_redesign_comparison_map(row, after)
            st_folium(comp_map, width=None, height=450, returned_objects=[])
        
        with c2:
            st.markdown("<div class='metric-label' style='margin-bottom:12px; color:#a78bfa;'>📈 SYSTEMIC IMPACT METRICS</div>", unsafe_allow_html=True)
            
            # Radar chart
            cats = ["Safety", "Accessibility", "Sustainability", "Walkability"]
            before_vals = [(10 - row["danger_score"]) * 10, row["accessibility_score"], row["sustainability_score"], row["walkability_index"]]
            after_vals = [(10 - after["redesigned_danger"]) * 10, after["redesigned_accessibility"], after["redesigned_sustainability"], after["redesigned_walkability"]]
            
            fig = go.Figure()
            fig.add_trace(go.Scatterpolar(r=before_vals+[before_vals[0]], theta=cats+[cats[0]], fill="toself", name="CURRENT", line_color="#ff3b5c", opacity=0.3))
            fig.add_trace(go.Scatterpolar(r=after_vals+[after_vals[0]], theta=cats+[cats[0]], fill="toself", name="OPTIMIZED", line_color="#00ff88", opacity=0.7))
            fig.update_layout(polar=dict(bgcolor="rgba(0,0,0,0)", radialaxis=dict(visible=False)), paper_bgcolor="rgba(3,7,18,0.6)", font_color="#cbd5e1", font_family="Inter", legend=dict(bgcolor="rgba(0,0,0,0)"), height=250, margin=dict(t=20, b=20, l=40, r=40))
            
            st.markdown('<div style="border:1px solid rgba(167,139,250,0.2); border-radius:12px; overflow:hidden; box-shadow:0 8px 32px rgba(0,0,0,0.2); margin-bottom:24px;">', unsafe_allow_html=True)
            st.plotly_chart(fig, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

            # Impact summary
            st.markdown(f"""
<div style="display:grid; grid-template-columns: 1fr 1fr; gap:16px;">
<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,255,136,0.3); border-radius:12px; padding:16px; text-align:center; box-shadow:0 4px 15px rgba(0,0,0,0.2);">
<div style="font-size:0.7rem; font-weight:700; color:#94a3b8; letter-spacing:1px; margin-bottom:8px;">CO₂ SAVED/YR</div>
<div class="mono" style="color:#00ff88; font-size:1.6rem; font-weight:800; text-shadow:0 0 10px rgba(0,255,136,0.3);">{gains['carbon_saved_per_year_tonnes']}t</div>
</div>
<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,212,255,0.3); border-radius:12px; padding:16px; text-align:center; box-shadow:0 4px 15px rgba(0,0,0,0.2);">
<div style="font-size:0.7rem; font-weight:700; color:#94a3b8; letter-spacing:1px; margin-bottom:8px;">WALK TRIPS</div>
<div class="mono" style="color:#00d4ff; font-size:1.6rem; font-weight:800; text-shadow:0 0 10px rgba(0,212,255,0.3);">+{gains['walk_increase_pct']}%</div>
</div>
<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(167,139,250,0.3); border-radius:12px; padding:16px; text-align:center; box-shadow:0 4px 15px rgba(0,0,0,0.2);">
<div style="font-size:0.7rem; font-weight:700; color:#94a3b8; letter-spacing:1px; margin-bottom:8px;">TREES PLANTED</div>
<div class="mono" style="color:#a78bfa; font-size:1.6rem; font-weight:800; text-shadow:0 0 10px rgba(167,139,250,0.3);">+{gains['trees_added']}</div>
</div>
<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(245,158,11,0.3); border-radius:12px; padding:16px; text-align:center; box-shadow:0 4px 15px rgba(0,0,0,0.2);">
<div style="font-size:0.7rem; font-weight:700; color:#94a3b8; letter-spacing:1px; margin-bottom:8px;">ACCIDENTS AVOIDED</div>
<div class="mono" style="color:#f59e0b; font-size:1.6rem; font-weight:800; text-shadow:0 0 10px rgba(245,158,11,0.3);">{gains['annual_accidents_saved']}/yr</div>
</div>
</div>
""", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════════════
# MODULE 3.5 — 3D STREET VISUALIZER  (HTML5 Canvas — smooth browser animation)
# ════════════════════════════════════════════════════════════════════════════════

elif "3D Street Visualizer" in page:
    from utils.street_canvas_animator import build_street_canvas_html, build_compare_html

    # ── Header ────────────────────────────────────────────────────────
    st.markdown("""
<div style="background: linear-gradient(135deg, rgba(0,212,255,0.06) 0%, rgba(124,58,237,0.06) 100%);
        border: 1px solid rgba(0,212,255,0.2); border-radius: 16px; padding: 32px; margin-bottom: 32px;
        box-shadow: 0 12px 40px rgba(0,0,0,0.3); backdrop-filter: blur(12px);">
  <div style="display:flex; align-items: center; gap: 12px; margin-bottom: 12px;">
    <span style="background: rgba(0,212,255,0.15); border: 1px solid rgba(0,212,255,0.4); color: #00d4ff;
                 padding: 6px 14px; border-radius: 30px; font-size: 0.65rem; font-weight: 800; letter-spacing: 2px; text-transform: uppercase;">
      <span style="display:inline-block; width:6px; height:6px; background:#00ff88; border-radius:50%; margin-right:6px; box-shadow:0 0 8px #00ff88;"></span>
      Canvas Engine • 60 FPS
    </span>
    <span style="color: #64748b; font-size: 0.8rem; letter-spacing: 2px; text-transform: uppercase; font-weight: 700;">Dynamic Street Simulator</span>
  </div>
  <h1 style="margin: 0 0 12px 0; font-family: 'Space Grotesk', sans-serif; font-size: 2.5rem; font-weight: 900; letter-spacing: -1px;">
    <span style="color: #fff;">Live Street Scene<br></span>
    <span style="background: linear-gradient(90deg, #00d4ff, #a78bfa); -webkit-background-clip: text; -webkit-text-fill-color: transparent;"> Animator</span>
  </h1>
  <div style="color: #cbd5e1; font-size: 1rem; line-height: 1.6;">
    Real-time browser-native animation — vehicles move, pedestrians walk, cyclists ride. Compare before/after or adjust parameters live.
  </div>
</div>
""", unsafe_allow_html=True)

    # ── Street selection ───────────────────────────────────────────────
    names = df["name"].tolist()
    st.markdown("<div style='color:#00d4ff; font-weight:700; margin-bottom:8px; font-size:0.85rem; letter-spacing:1px;'>🎯 SELECT TARGET STREET</div>", unsafe_allow_html=True)
    selected_street = st.selectbox("", names, label_visibility="collapsed", key='street_3d_selector')
    row = df[df['name'] == selected_street].iloc[0]

    # Precompute before/after values
    rw   = float(row.get('road_width', 14.0))
    fp_b = float(row.get('sidewalk_width', 1.2))
    nl_b = int(row.get('num_lanes', 4))
    vs_b = float(row.get('vehicle_speed', 60.0))
    fp_a = 2.5; cy_a = 2.0; gr_a = 2.0
    nl_a = max(2, nl_b - 1); vs_a = max(20.0, vs_b * 0.65)

    db = float(row.get('danger_score', 6.5));       da = max(1.0, db * 0.4)
    ab = float(row.get('accessibility_score', 50)); aa = min(100, ab * 1.6)
    sb = float(row.get('sustainability_score', 50));sa = min(100, sb * 1.5)
    wb = float(row.get('walkability_index', 50));   wa = min(100, wb * 1.4)

    # ── View mode ─────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    view_mode = st.radio("View Mode",
        ["🎮 Live Animation", "📊 Side-by-Side Comparison", "🔄 Smooth Transformation", "🧊 Plotly 3D Figure"],
        horizontal=True)

    st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:24px 0;'>", unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════
    # MODE 1 — LIVE ANIMATION (single scene, dynamic sliders)
    # ══════════════════════════════════════════════════════════════════
    if "Live Animation" in view_mode:
        st.markdown("<div class='metric-label' style='margin-bottom:12px; color:#a78bfa;'>⚙️ DYNAMIC PARAMETERS — adjust and watch the scene update instantly</div>", unsafe_allow_html=True)

        c1,c2,c3,c4,c5 = st.columns(5)
        with c1: fp_w = st.slider("Footpath Width (m)", 0.5, 5.0, fp_b, 0.1, key='fp_w')
        with c2: cy_w = st.slider("Cycle Lane (m)", 0.0, 3.5, cy_a, 0.1, key='cy_w')
        with c3: gr_w = st.slider("Green Zone (m)", 0.0, 3.5, gr_a, 0.1, key='gr_w')
        with c4: n_lanes = st.slider("Lanes", 2, 6, nl_b, 1, key='n_lanes')
        with c5: v_speed = st.slider("Vehicle Speed (km/h)", 20, 100, int(vs_b), 5, key='v_speed')

        pc1, pc2 = st.columns(2)
        with pc1: show_ped = st.checkbox("Show Pedestrians", value=True, key='show_ped')
        with pc2: show_cyc = st.checkbox("Show Cyclists",   value=True, key='show_cyc')

        st.markdown("<br>", unsafe_allow_html=True)
        components.html(build_street_canvas_html(
            road_width=rw, footpath_width=fp_w, cycle_width=cy_w, green_width=gr_w,
            num_lanes=n_lanes, vehicle_speed=float(v_speed),
            show_pedestrians=show_ped, show_cyclists=show_cyc,
            street_name=selected_street, mode="live", height_px=520,
        ), height=540, scrolling=False)

        # Metric cards
        st.markdown("<div class='metric-label' style='margin-top:24px; margin-bottom:12px;'>📊 CURRENT DESIGN METRICS</div>", unsafe_allow_html=True)
        total_w = fp_w*2 + cy_w*2 + gr_w*2 + rw*0.6
        ms1,ms2,ms3,ms4,ms5 = st.columns(5)
        ms1.markdown(f"<div style='background:rgba(0,212,255,0.08);border:1px solid rgba(0,212,255,0.3);border-radius:12px;padding:14px;text-align:center;'><div style='font-size:0.65rem;color:#94a3b8;margin-bottom:6px;'>TOTAL WIDTH</div><div style='font-size:1.6rem;font-weight:800;color:#00d4ff;'>{total_w:.1f}m</div></div>", unsafe_allow_html=True)
        ms2.markdown(f"<div style='background:rgba(245,158,11,0.08);border:1px solid rgba(245,158,11,0.3);border-radius:12px;padding:14px;text-align:center;'><div style='font-size:0.65rem;color:#94a3b8;margin-bottom:6px;'>VEHICLE SPEED</div><div style='font-size:1.6rem;font-weight:800;color:#f59e0b;'>{v_speed} km/h</div></div>", unsafe_allow_html=True)
        ms3.markdown(f"<div style='background:rgba(0,255,136,0.08);border:1px solid rgba(0,255,136,0.3);border-radius:12px;padding:14px;text-align:center;'><div style='font-size:0.65rem;color:#94a3b8;margin-bottom:6px;'>GREEN COVER</div><div style='font-size:1.6rem;font-weight:800;color:#00ff88;'>{gr_w*2:.1f}m</div></div>", unsafe_allow_html=True)
        ms4.markdown(f"<div style='background:rgba(59,130,246,0.08);border:1px solid rgba(59,130,246,0.3);border-radius:12px;padding:14px;text-align:center;'><div style='font-size:0.65rem;color:#94a3b8;margin-bottom:6px;'>CYCLE LANES</div><div style='font-size:1.6rem;font-weight:800;color:#3b82f6;'>{cy_w*2:.1f}m</div></div>", unsafe_allow_html=True)
        ms5.markdown(f"<div style='background:rgba(167,139,250,0.08);border:1px solid rgba(167,139,250,0.3);border-radius:12px;padding:14px;text-align:center;'><div style='font-size:0.65rem;color:#94a3b8;margin-bottom:6px;'>VEHICLE LANES</div><div style='font-size:1.6rem;font-weight:800;color:#a78bfa;'>{n_lanes}</div></div>", unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════
    # MODE 2 — SIDE-BY-SIDE COMPARISON (both panels animated)
    # ══════════════════════════════════════════════════════════════════
    elif "Side-by-Side" in view_mode:
        st.markdown("<div class='metric-label' style='margin-bottom:6px; color:#00d4ff;'>📊 BEFORE vs AFTER — both panels are fully animated with moving vehicles, pedestrians & cyclists</div>", unsafe_allow_html=True)
        st.markdown("<div style='color:#94a3b8; font-size:0.88rem; margin-bottom:16px;'>Left = existing dangerous conditions &nbsp;|&nbsp; Right = IRC:103-compliant optimised design. Both scenes are live.</div>", unsafe_allow_html=True)

        components.html(build_compare_html(
            road_width=rw,
            fp_before=fp_b, cy_before=0.0, gr_before=0.0, lanes_before=nl_b, speed_before=vs_b,
            fp_after=fp_a,  cy_after=cy_a,  gr_after=gr_a,  lanes_after=nl_a,  speed_after=vs_a,
            street_name=selected_street, height_px=500,
            danger_before=db, danger_after=da,
            access_before=ab, access_after=aa,
            sustain_before=sb, sustain_after=sa,
            walk_before=wb, walk_after=wa,
        ), height=510, scrolling=False)

        # Detailed metric comparison cards below
        st.markdown("<div class='metric-label' style='margin-top:20px; margin-bottom:12px;'>📈 DETAILED IMPACT METRICS</div>", unsafe_allow_html=True)
        mc1,mc2,mc3,mc4 = st.columns(4)
        for col, label, bv, av, bc, ac in [
            (mc1,"DANGER SCORE",     db, da, "#ff3b5c","#00ff88"),
            (mc2,"ACCESSIBILITY",    ab, aa, "#f59e0b","#00d4ff"),
            (mc3,"SUSTAINABILITY",   sb, sa, "#f59e0b","#00ff88"),
            (mc4,"WALKABILITY INDEX",wb, wa, "#f59e0b","#a78bfa"),
        ]:
            delta = av - bv if label != "DANGER SCORE" else bv - av
            sign  = "+" if delta > 0 else ""
            col.markdown(f"""
<div style='background:rgba(3,7,18,0.7);border:1px solid rgba(255,255,255,0.1);border-radius:14px;padding:18px;text-align:center;'>
  <div style='font-size:0.65rem;color:#64748b;letter-spacing:1px;margin-bottom:10px;'>{label}</div>
  <div style='display:flex;justify-content:center;align-items:center;gap:10px;'>
    <div>
      <div style='font-size:0.6rem;color:#94a3b8;margin-bottom:2px;'>BEFORE</div>
      <div style='font-size:1.5rem;font-weight:800;color:{bc};'>{bv:.1f}</div>
    </div>
    <div style='color:#475569;font-size:1.2rem;'>→</div>
    <div>
      <div style='font-size:0.6rem;color:#94a3b8;margin-bottom:2px;'>AFTER</div>
      <div style='font-size:1.5rem;font-weight:800;color:{ac};'>{av:.1f}</div>
    </div>
  </div>
  <div style='margin-top:8px;background:rgba(0,255,136,0.1);border:1px solid rgba(0,255,136,0.3);border-radius:8px;padding:4px 0;'>
    <span style='color:#00ff88;font-size:0.8rem;font-weight:800;'>{sign}{delta:.1f} improvement</span>
  </div>
</div>""", unsafe_allow_html=True)

        # Design specs comparison table
        st.markdown("<div class='metric-label' style='margin-top:20px; margin-bottom:12px;'>🔧 DESIGN SPECIFICATION COMPARISON</div>", unsafe_allow_html=True)
        spec_html = f"""
<div style='background:rgba(3,7,18,0.6);border:1px solid rgba(255,255,255,0.08);border-radius:12px;overflow:hidden;'>
<table style='width:100%;border-collapse:collapse;font-size:0.85rem;'>
<thead><tr style='border-bottom:1px solid rgba(255,255,255,0.1);'>
  <th style='padding:12px 16px;text-align:left;color:#64748b;font-size:0.7rem;letter-spacing:1px;'>PARAMETER</th>
  <th style='padding:12px 16px;text-align:center;color:#ff3b5c;font-size:0.7rem;letter-spacing:1px;'>⚠️ EXISTING</th>
  <th style='padding:12px 16px;text-align:center;color:#00ff88;font-size:0.7rem;letter-spacing:1px;'>✨ OPTIMISED</th>
  <th style='padding:12px 16px;text-align:center;color:#a78bfa;font-size:0.7rem;letter-spacing:1px;'>CHANGE</th>
</tr></thead><tbody>
{"".join([
    f"<tr style='border-bottom:1px solid rgba(255,255,255,0.05);'><td style='padding:10px 16px;color:#cbd5e1;'>{p}</td><td style='padding:10px 16px;text-align:center;color:#ff3b5c;font-weight:700;'>{b}</td><td style='padding:10px 16px;text-align:center;color:#00ff88;font-weight:700;'>{a}</td><td style='padding:10px 16px;text-align:center;color:#a78bfa;font-weight:700;'>{d}</td></tr>"
    for p,b,a,d in [
        ("Footpath Width", f"{fp_b:.1f}m", f"{fp_a:.1f}m", f"+{fp_a-fp_b:.1f}m"),
        ("Cycle Lane",     "None",          f"{cy_a:.1f}m each", "New"),
        ("Green Zone",     "None",          f"{gr_a:.1f}m each", "New"),
        ("Vehicle Lanes",  str(nl_b),       str(nl_a),    f"-{nl_b-nl_a}"),
        ("Vehicle Speed",  f"{vs_b:.0f} km/h", f"{vs_a:.0f} km/h", f"-{vs_b-vs_a:.0f} km/h"),
        ("Road Width",     f"{rw:.1f}m",    f"{rw:.1f}m", "Same"),
    ]
])}
</tbody></table></div>"""
        st.markdown(spec_html, unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════
    # MODE 3 — SMOOTH TRANSFORMATION (embedded slider)
    # ══════════════════════════════════════════════════════════════════
    elif "Smooth Transformation" in view_mode:
        st.markdown("<div class='metric-label' style='margin-bottom:8px; color:#00d4ff;'>🔄 SMOOTH TRANSFORMATION — drag the slider inside the scene to transform in real-time</div>", unsafe_allow_html=True)
        st.markdown("<div style='color:#94a3b8; font-size:0.88rem; margin-bottom:16px;'>The scene smoothly interpolates from existing dangerous conditions to the IRC:103-optimised design. Vehicles, pedestrians and cyclists update as you drag.</div>", unsafe_allow_html=True)

        components.html(build_street_canvas_html(
            road_width=rw, footpath_width=fp_b, cycle_width=0.0, green_width=0.0,
            num_lanes=nl_b, vehicle_speed=vs_b,
            show_pedestrians=True, show_cyclists=True,
            street_name=selected_street, mode="transform", height_px=540,
        ), height=560, scrolling=False)

        st.markdown("<div class='metric-label' style='margin-top:20px; margin-bottom:12px;'>📊 BEFORE → AFTER METRICS</div>", unsafe_allow_html=True)
        mc1,mc2,mc3,mc4 = st.columns(4)
        mc1.markdown(f"<div style='background:rgba(3,7,18,0.6);border:1px solid rgba(255,59,92,0.3);border-radius:12px;padding:16px;text-align:center;'><div style='font-size:0.65rem;color:#94a3b8;margin-bottom:6px;'>DANGER SCORE</div><div style='font-size:1.4rem;font-weight:800;color:#ff3b5c;'>{db:.1f}</div><div style='color:#475569;'>→</div><div style='font-size:1.4rem;font-weight:800;color:#00ff88;'>{da:.1f}</div></div>", unsafe_allow_html=True)
        mc2.markdown(f"<div style='background:rgba(3,7,18,0.6);border:1px solid rgba(0,212,255,0.3);border-radius:12px;padding:16px;text-align:center;'><div style='font-size:0.65rem;color:#94a3b8;margin-bottom:6px;'>ACCESSIBILITY</div><div style='font-size:1.4rem;font-weight:800;color:#f59e0b;'>{ab:.0f}</div><div style='color:#475569;'>→</div><div style='font-size:1.4rem;font-weight:800;color:#00d4ff;'>{aa:.0f}</div></div>", unsafe_allow_html=True)
        mc3.markdown(f"<div style='background:rgba(3,7,18,0.6);border:1px solid rgba(0,255,136,0.3);border-radius:12px;padding:16px;text-align:center;'><div style='font-size:0.65rem;color:#94a3b8;margin-bottom:6px;'>SUSTAINABILITY</div><div style='font-size:1.4rem;font-weight:800;color:#f59e0b;'>{sb:.0f}</div><div style='color:#475569;'>→</div><div style='font-size:1.4rem;font-weight:800;color:#00ff88;'>{sa:.0f}</div></div>", unsafe_allow_html=True)
        mc4.markdown(f"<div style='background:rgba(3,7,18,0.6);border:1px solid rgba(167,139,250,0.3);border-radius:12px;padding:16px;text-align:center;'><div style='font-size:0.65rem;color:#94a3b8;margin-bottom:6px;'>WALKABILITY</div><div style='font-size:1.4rem;font-weight:800;color:#f59e0b;'>{wb:.0f}</div><div style='color:#475569;'>→</div><div style='font-size:1.4rem;font-weight:800;color:#a78bfa;'>{wa:.0f}</div></div>", unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════
    # MODE 4 — PLOTLY 3D FIGURE (Restored)
    # ══════════════════════════════════════════════════════════════════
    elif "Plotly 3D Figure" in view_mode:
        from utils.street_3d_animator import Street3DAnimator
        
        st.markdown("<div class='metric-label' style='margin-bottom:8px; color:#00d4ff;'>🧊 PLOTLY 3D STATIC FIGURE</div>", unsafe_allow_html=True)
        st.markdown("<div style='color:#94a3b8; font-size:0.88rem; margin-bottom:16px;'>Interactive 3D representation showing the Before and After states. Use mouse to rotate, pan, and zoom.</div>", unsafe_allow_html=True)
        
        animator = Street3DAnimator()
        
        t1, t2 = st.tabs(["⚠️ BEFORE (Existing)", "✨ AFTER (Optimized)"])
        
        with t1:
            layout_b = animator.create_dynamic_layout(rw, fp_b, 0.0, 0.0, nl_b)
            fig_b = animator.create_complete_animated_scene(layout_b, 0, f"BEFORE: {selected_street}")
            st.plotly_chart(fig_b, use_container_width=True)
            
        with t2:
            layout_a = animator.create_dynamic_layout(rw, fp_a, cy_a, gr_a, nl_a)
            fig_a = animator.create_complete_animated_scene(layout_a, 0, f"AFTER: {selected_street}")
            st.plotly_chart(fig_a, use_container_width=True)

    # ── Legend ────────────────────────────────────────────────────────
    st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:30px 0;'>", unsafe_allow_html=True)
    st.markdown("<div class='metric-label' style='margin-bottom:16px;'>🎨 ELEMENT LEGEND</div>", unsafe_allow_html=True)
    legend = [('#c8b89a','Footpath','🚶'),('#16a34a','Green Zone','🌳'),('#1e3a8a','Cycle Track','🚴'),
              ('#1c1c2e','Carriageway','🛣️'),('#facc15','Center Line','➖'),('#f8fafc','Crosswalk','🦓'),
              ('#dc2626','Vehicles','🚗'),('#f97316','Pedestrians','👤')]
    lcols = st.columns(4)
    for idx, (color, label, emoji) in enumerate(legend):
        with lcols[idx % 4]:
            st.markdown(f"<div style='display:flex;align-items:center;gap:8px;margin-bottom:8px;'><div style='width:16px;height:16px;background:{color};border-radius:4px;border:1px solid rgba(255,255,255,0.2);'></div><span style='font-size:0.85rem;color:#cbd5e1;'>{emoji} {label}</span></div>", unsafe_allow_html=True)


# MODULE 4 — STREET VISION AI (NEXT-GEN AI URBAN REDESIGN SYSTEM)
# ════════════════════════════════════════════════════════════════════════════════

elif "Street Vision" in page:
    import os, base64
    from utils.street_vision_ai import REDESIGN_FEATURES, STYLE_PRESETS, build_redesign_prompt, generate_redesign, analyze_uploaded_image, estimate_street_dimensions, compute_redesign_metrics, img_bytes_to_b64_uri, resize_image_bytes, enhance_output_image, get_pipeline_diagram_html
    from utils.budget_estimator import estimate_project_budget, format_inr, get_budget_pie_data, calculate_social_roi, FEATURE_COST_MAP

    # ── PREMIUM UI/UX HEADER ────────────────────────────────────────────
    st.markdown("""
<div style="background: linear-gradient(135deg, rgba(0,212,255,0.06) 0%, rgba(0,255,136,0.06) 100%);
            border: 1px solid rgba(0,212,255,0.2); border-radius: 16px; padding: 32px; margin-bottom: 32px;
            box-shadow: 0 12px 40px rgba(0,0,0,0.3); backdrop-filter: blur(12px); position: relative; overflow: hidden; display: flex; align-items: center; justify-content: space-between;">
  <div style="position: absolute; top: -50%; left: -10%; width: 50%; height: 200%; 
              background: radial-gradient(circle, rgba(0,212,255,0.1) 0%, transparent 70%); transform: rotate(30deg);"></div>
  <div style="position: relative; z-index: 1; flex: 1;">
    <div style="display:flex; align-items: center; gap: 12px; margin-bottom: 12px;">
      <span style="background: rgba(0,212,255,0.15); border: 1px solid rgba(0,212,255,0.4); color: #00d4ff; 
                   padding: 6px 14px; border-radius: 30px; font-size: 0.65rem; font-weight: 800; letter-spacing: 2px; text-transform: uppercase;
                   box-shadow: 0 0 15px rgba(0,212,255,0.3);">
        <span style="display:inline-block; width:6px; height:6px; background:#00ff88; border-radius:50%; margin-right:6px; box-shadow:0 0 8px #00ff88; animation: pulse 2s infinite;"></span>
        Engine Active
      </span>
      <span style="color: #64748b; font-size: 0.8rem; letter-spacing: 2px; text-transform: uppercase; font-weight: 700;">PedSafe City OS</span>
    </div>
    <h1 style="margin: 0 0 12px 0; padding: 0; font-family: 'Space Grotesk', sans-serif; font-size: 3rem; font-weight: 900; letter-spacing: -1px; line-height: 1.1;">
      <span style="color: #fff; text-shadow: 0 0 20px rgba(255,255,255,0.1);">Transform Unsafe Streets into<br></span>
      <span style="background: linear-gradient(90deg, #00d4ff, #00ff88); -webkit-background-clip: text; -webkit-text-fill-color: transparent;"> Safe, Smart Spaces</span>
    </h1>
    <div style="color: #cbd5e1; font-size: 1.1rem; font-weight: 400; line-height: 1.6; max-width: 90%; text-shadow: 0 2px 4px rgba(0,0,0,0.5); margin-bottom: 24px;">
      AI-powered pedestrian-first street redesign platform. Upload any street photo to instantly visualize sustainable, human-centric transformations.
    </div>
    <div style="display: flex; gap: 16px;">
      <div style="background: linear-gradient(90deg, #00d4ff, #00ff88); color: #000; padding: 12px 28px; border-radius: 30px; font-weight: 800; font-family: 'Space Grotesk', sans-serif; font-size: 0.9rem; letter-spacing: 1px; text-transform: uppercase; box-shadow: 0 4px 15px rgba(0,255,136,0.4);">
        ↓ Upload Street
      </div>
    </div>
  </div>
  <div style="position: relative; z-index: 1; flex: 0.4; display: flex; flex-direction: column; gap: 12px; align-items: flex-end;">
    <div style="background: rgba(3,7,18,0.6); border: 1px solid rgba(0,212,255,0.2); padding: 12px 20px; border-radius: 12px; backdrop-filter: blur(8px); display: flex; align-items: center; gap: 16px; width: 220px; transform: translateX(-20px);">
      <div style="font-size: 1.8rem;">🛡️</div>
      <div>
        <div style="font-size: 0.65rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 1px; font-weight: 700;">Safety Score</div>
        <div style="color: #00ff88; font-size: 1.2rem; font-weight: 800; font-family: 'Space Grotesk', sans-serif;">+45% ↑</div>
      </div>
    </div>
    <div style="background: rgba(3,7,18,0.6); border: 1px solid rgba(0,212,255,0.2); padding: 12px 20px; border-radius: 12px; backdrop-filter: blur(8px); display: flex; align-items: center; gap: 16px; width: 220px;">
      <div style="font-size: 1.8rem;">🚶</div>
      <div>
        <div style="font-size: 0.65rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 1px; font-weight: 700;">Accessibility</div>
        <div style="color: #00d4ff; font-size: 1.2rem; font-weight: 800; font-family: 'Space Grotesk', sans-serif;">+60% ↑</div>
      </div>
    </div>
    <div style="background: rgba(3,7,18,0.6); border: 1px solid rgba(0,212,255,0.2); padding: 12px 20px; border-radius: 12px; backdrop-filter: blur(8px); display: flex; align-items: center; gap: 16px; width: 220px; transform: translateX(-20px);">
      <div style="font-size: 1.8rem;">🌿</div>
      <div>
        <div style="font-size: 0.65rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 1px; font-weight: 700;">Sustainability</div>
        <div style="color: #22c55e; font-size: 1.2rem; font-weight: 800; font-family: 'Space Grotesk', sans-serif;">+30% ↑</div>
      </div>
    </div>
  </div>
</div>
<!-- HOW IT WORKS (3 STEPS) -->
<div style="display: flex; justify-content: space-between; gap: 20px; margin-bottom: 40px; text-align: center;">
  <div style="flex: 1; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); padding: 24px; border-radius: 16px;">
    <div style="font-size: 2.5rem; margin-bottom: 12px;">📸</div>
    <h3 style="margin:0 0 6px 0; color:#fff; font-family:'Space Grotesk', sans-serif; font-size: 1.1rem;">1. Upload Street</h3>
    <div style="color:#64748b; font-size:0.85rem;">Drag & drop any unsafe street photo.</div>
  </div>
  <div style="flex: 1; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); padding: 24px; border-radius: 16px;">
    <div style="font-size: 2.5rem; margin-bottom: 12px;">🧠</div>
    <h3 style="margin:0 0 6px 0; color:#fff; font-family:'Space Grotesk', sans-serif; font-size: 1.1rem;">2. AI Analyzes</h3>
    <div style="color:#64748b; font-size:0.85rem;">Scans geometry & detects missing infra.</div>
  </div>
  <div style="flex: 1; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); padding: 24px; border-radius: 16px;">
    <div style="font-size: 2.5rem; margin-bottom: 12px;">✨</div>
    <h3 style="margin:0 0 6px 0; color:#fff; font-family:'Space Grotesk', sans-serif; font-size: 1.1rem;">3. See Redesign</h3>
    <div style="color:#64748b; font-size:0.85rem;">Instantly view the stunning transformation.</div>
  </div>
</div>
<div style="display:flex;align-items:center;gap:14px;margin-bottom:20px;">
  <div style="height:1px;flex:1;background:linear-gradient(90deg,transparent,rgba(0,212,255,0.4));"></div>
  <span style="font-family:'Space Grotesk',sans-serif;font-size:0.75rem;color:#00d4ff;letter-spacing:5px;text-transform:uppercase;font-weight:700;text-shadow:0 0 10px rgba(0,212,255,0.5);">🚀 START AI DEMO NOW</span>
  <div style="height:1px;flex:1;background:linear-gradient(90deg,rgba(0,212,255,0.4),transparent);"></div>
</div>
""", unsafe_allow_html=True)

    # ── Upload Before → Loading → After Reveal ─────────────────────────────────
    _img_dir = os.path.join(os.path.dirname(__file__), "imagesbefaft")

    # Pair map: uploaded filename stem → after filename
    _PAIR_MAP = {
        "1":   {"after": "1.1.jpeg",  "label": "NH-69 Intersection",  "tags": ["Road Markings", "Lane Discipline", "Zebra Crossings"]},
        "2":   {"after": "2.1.jpeg",  "label": "Highway Corridor",     "tags": ["Smart Bus Stop", "Solar Lights", "Green Belt", "Cycle Lane"]},
        "3":   {"after": "3.1.jpeg",  "label": "Urban Stretch",        "tags": ["Footpaths", "Traffic Calming", "Green Cover"]},
        "4":   {"after": "4.1.jpeg",  "label": "Local Road",           "tags": ["Safety Markings", "Accessibility", "Lighting"]},
        "5":   {"after": "5.1.jpeg",  "label": "City Center",          "tags": ["Pedestrian Plaza", "Smart Traffic Signals", "Universal Access"]},
        "6":   {"after": "6.1.jpeg",  "label": "Residential Avenue",   "tags": ["Traffic Calming", "Green Buffer", "Protected Cycle Lane"]},
    }

    def _to_b64(raw_bytes, ext="jpeg"):
        mime = "jpeg" if ext in ("jpg","jpeg") else "png"
        return f"data:image/{mime};base64,{base64.b64encode(raw_bytes).decode()}"

    def _file_to_b64(path):
        ext = os.path.splitext(path)[1].lower().lstrip(".")
        with open(path, "rb") as f:
            return _to_b64(f.read(), ext)

    st.markdown("""
    <style>
    [data-testid="stFileUploaderDropzone"] {
        background: rgba(0,212,255,0.03);
        border: 2px dashed rgba(0,212,255,0.4);
        border-radius: 16px;
        padding: 40px;
        transition: all 0.3s ease;
    }
    [data-testid="stFileUploaderDropzone"]:hover {
        background: rgba(0,212,255,0.08);
        border-color: rgba(0,255,136,0.8);
        box-shadow: 0 0 20px rgba(0,255,136,0.2);
    }
    </style>
    <div style='text-align:center; margin-bottom: 8px;'>
      <h2 style='font-family:Space Grotesk,sans-serif;color:#fff;margin:0;'>Upload Street Image</h2>
      <div style='color:#94a3b8;font-size:0.9rem;margin-top:6px;'>Upload 1.jpeg to 6.jpeg from the <b>imagesbefaft/input</b> folder for the instant AI demo</div>
    </div>
    """, unsafe_allow_html=True)

    demo_upload = st.file_uploader(
        "Upload Before Image (1.jpeg / 2.jpeg / ... / 6.jpeg from input folder)",
        type=["jpg", "jpeg", "png"],
        key="demo_before_upload",
        label_visibility="collapsed",
    )

    if demo_upload is not None:
        # Identify which pair this is from the filename stem
        stem = os.path.splitext(demo_upload.name)[0]   # e.g. "1" or "2"
        pair_info = _PAIR_MAP.get(stem)

        # Read uploaded bytes
        before_bytes = demo_upload.read()
        before_b64   = _to_b64(before_bytes, os.path.splitext(demo_upload.name)[1].lstrip("."))

        if pair_info:
            after_path = os.path.join(_img_dir, "output", pair_info["after"])
            after_b64  = _file_to_b64(after_path)
            site_label = pair_info["label"]
            site_tags  = pair_info["tags"]


            # ── Tag pills ──────────────────────────────────────────────────
            tag_colors = ["#00ff88","#00d4ff","#f59e0b","#7c3aed","#ff3b5c"]
            tag_html = "<div style='display:flex;flex-wrap:wrap;gap:7px;margin:10px 0 14px;'>"
            for ti, tag in enumerate(site_tags):
                c = tag_colors[ti % len(tag_colors)]
                tag_html += f"<span style='background:rgba(0,0,0,0.35);border:1px solid {c}55;border-radius:20px;padding:3px 11px;font-size:0.7rem;color:{c};'>✦ {tag}</span>"
            tag_html += f"<span style='margin-left:auto;font-size:0.7rem;color:#64748b;'>📍 {site_label}</span></div>"
            st.markdown(tag_html, unsafe_allow_html=True)

            # ── Unified Loading + Drag Slider (HTML/JS) ──────────────────────
            slider_html = f"""
<style>
.rv-wrap {{
  position: relative; width: 100%; border-radius: 16px; overflow: hidden;
  box-shadow: 0 0 60px rgba(0,212,255,0.22), 0 0 120px rgba(0,255,136,0.08);
  border: 1px solid rgba(0,212,255,0.28); user-select: none;
  background: #000;
}}
/* Images stack exactly, height is auto to preserve natural ratio */
.rv-img {{
  width: 100%; height: auto; max-height: 70vh; object-fit: contain; display: block;
}}
.rv-after {{
  position: absolute; top: 0; left: 0; width: 100%; height: 100%;
}}
.rv-before {{
  position: absolute; top: 0; left: 0; width: 100%; height: 100%;
  clip-path: inset(0 50% 0 0); /* Reveals left 50% of before image */
}}
.rv-line {{
  position: absolute; top: 0; left: 50%; transform: translateX(-50%);
  width: 3px; height: 100%; cursor: ew-resize; z-index: 10;
  background: linear-gradient(180deg, #00d4ff, #00ff88, #00d4ff);
  box-shadow: 0 0 16px #00d4ff, 0 0 32px rgba(0,212,255,0.4);
}}
.rv-knob {{
  position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
  width: 50px; height: 50px; background: rgba(3,7,18,0.92);
  border: 2.5px solid #00d4ff; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 1.1rem; color: #00d4ff;
  animation: kpulse 2s ease-in-out infinite;
}}
@keyframes kpulse {{
  0%,100% {{ box-shadow: 0 0 18px rgba(0,212,255,0.6); }}
  50% {{ box-shadow: 0 0 36px rgba(0,212,255,1), 0 0 60px rgba(0,255,136,0.4); }}
}}
.rv-lbl {{
  position: absolute; bottom: 14px; padding: 5px 14px; border-radius: 20px;
  font-family: 'Space Grotesk', sans-serif; font-size: 0.72rem; font-weight: 700;
  letter-spacing: 1px; text-transform: uppercase; z-index: 5;
}}
.rv-lb {{ left: 14px; background: rgba(255,59,92,0.9); color: #fff; border: 1px solid #ff3b5c88; }}
.rv-la {{ right: 14px; background: rgba(0,255,136,0.9); color: #000; border: 1px solid #00ff8888; }}
.rv-badge {{
  position: absolute; top: 14px; left: 50%; transform: translateX(-50%);
  background: rgba(3,7,18,0.85); border: 1px solid rgba(0,212,255,0.5);
  border-radius: 20px; padding: 4px 16px; white-space: nowrap; z-index: 5;
  font-family: 'Space Grotesk', sans-serif;
  font-size: 0.65rem; color: #00d4ff; letter-spacing: 2px; text-transform: uppercase;
}}
.rv-site {{
  position: absolute; top: 14px; left: 14px; z-index: 5;
  background: rgba(124,58,237,0.88); border: 1px solid #7c3aed88;
  border-radius: 8px; padding: 4px 10px;
  font-family: 'Space Grotesk', sans-serif;
  font-size: 0.65rem; color: #fff; font-weight: 700; letter-spacing: 1px;
}}
#loading-overlay {{
  position: absolute; top: 0; left: 0; width: 100%; height: 100%;
  background: rgba(3,7,18,0.95); z-index: 50;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  transition: opacity 0.6s ease; backdrop-filter: blur(8px);
}}
.loader-box {{
  background: rgba(0,0,0,0.6); border: 1px solid rgba(0,212,255,0.3);
  border-radius: 16px; padding: 30px 40px; text-align: center;
  box-shadow: 0 0 40px rgba(0,212,255,0.15);
}}
#loader-icon {{ font-size: 2.8rem; margin-bottom: 12px; }}
#loader-text {{
  font-family: 'Space Grotesk', sans-serif; font-size: 1.1rem;
  color: #e2e8f0; font-weight: 600; letter-spacing: 0.5px; margin-bottom: 20px;
}}
.progress-container {{
  width: 240px; height: 8px; background: rgba(255,255,255,0.1);
  border-radius: 20px; overflow: hidden; margin: 0 auto;
}}
#loader-bar {{
  width: 0%; height: 100%; border-radius: 20px;
  background: linear-gradient(90deg, #00d4ff, #00ff88);
  transition: width 0.5s ease; box-shadow: 0 0 12px #00d4ff;
}}
</style>

<div class="rv-wrap" id="rvw">
  <!-- AFTER image is base -->
  <img class="rv-img" src="{after_b64}" alt="After" />
  <!-- BEFORE image sits on top, clipped -->
  <img class="rv-img rv-before" id="rvbp" src="{before_b64}" alt="Before" />
  
  <div class="rv-line" id="rvl"><div class="rv-knob">◀▶</div></div>
  <div class="rv-lbl rv-lb">⚠ BEFORE</div>
  <div class="rv-lbl rv-la">✓ AI REDESIGN</div>
  <div class="rv-badge">← DRAG TO COMPARE →</div>
  <div class="rv-site">SITE {stem}</div>

  <!-- Smooth cinematic loading screen -->
  <div id="loading-overlay">
    <div class="loader-box">
      <div id="loader-icon">🔍</div>
      <div id="loader-text">Scanning street geometry…</div>
      <div class="progress-container">
        <div id="loader-bar"></div>
      </div>
    </div>
  </div>
</div>

<script>
(function(){{
  // Loading Animation Logic
  const steps = [
    {{i:"🧠", t:"Running PedSafe AI vision model…", p:30}},
    {{i:"🌿", t:"Calculating green cover index…", p:60}},
    {{i:"🚶", t:"Optimising pedestrian flow…", p:85}},
    {{i:"⚡", t:"Generating urban redesign…", p:100}}
  ];
  let step = 0;
  let overlay = document.getElementById("loading-overlay");
  
  // Start with 10% progress immediately
  setTimeout(() => document.getElementById("loader-bar").style.width = "10%", 100);

  let intv = setInterval(() => {{
    if(step >= steps.length) {{
      clearInterval(intv);
      setTimeout(() => {{
        overlay.style.opacity = "0";
        setTimeout(() => overlay.style.display = "none", 600);
      }}, 500);
      return;
    }}
    document.getElementById("loader-icon").innerText = steps[step].i;
    document.getElementById("loader-text").innerText = steps[step].t;
    document.getElementById("loader-bar").style.width = steps[step].p + "%";
    step++;
  }}, 900); // 900ms per step

  // Drag Slider Logic
  var w=document.getElementById("rvw"),
      bp=document.getElementById("rvbp"),
      ln=document.getElementById("rvl");
  var drag=false;
  function mv(e){{
    var r=w.getBoundingClientRect();
    var cx=e.clientX!==undefined ? e.clientX : e.touches[0].clientX;
    var pct=Math.max(0.01, Math.min(0.99, (cx-r.left)/r.width));
    
    // Using clip-path for perfect ratio handling
    var rightClip = (1 - pct) * 100;
    bp.style.clipPath = "inset(0 " + rightClip + "% 0 0)";
    ln.style.left = (pct * 100) + "%";
  }}
  ln.addEventListener("mousedown",function(e){{drag=true;e.preventDefault();}});
  document.addEventListener("mouseup",function(){{drag=false;}});
  document.addEventListener("mousemove",function(e){{if(drag)mv(e);}});
  ln.addEventListener("touchstart",function(e){{drag=true;}},{{passive:true}});
  document.addEventListener("touchend",function(){{drag=false;}});
  document.addEventListener("touchmove",function(e){{if(drag)mv(e);}},{{passive:true}});
}})();
</script>
"""
            components.html(slider_html, height=580, scrolling=False)

            # ── 4 CLEAN SCORE CARDS ─────────────────────────────────────────
            s_safety = {"1": 92, "2": 88, "3": 95, "4": 90, "5": 94, "6": 91}.get(stem, 92)
            s_access = {"1": 85, "2": 94, "3": 89, "4": 92, "5": 96, "6": 93}.get(stem, 94)
            s_sustain= {"1": 80, "2": 96, "3": 92, "4": 85, "5": 88, "6": 95}.get(stem, 96)
            s_walk   = {"1": 88, "2": 90, "3": 94, "4": 96, "5": 98, "6": 92}.get(stem, 90)

            cards_html = f"""
            <style>
            .score-card {{ background: rgba(3,7,18,0.7); border: 1px solid rgba(255,255,255,0.1); border-radius: 16px; padding: 20px; box-shadow: 0 8px 24px rgba(0,0,0,0.2); }}
            .sc-title {{ color: #94a3b8; font-size: 0.8rem; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 12px; display: flex; justify-content: space-between; }}
            .sc-value {{ font-family: 'Space Grotesk', sans-serif; font-size: 2.2rem; font-weight: 800; color: #fff; margin-bottom: 12px; }}
            .sc-bar-bg {{ width: 100%; height: 6px; background: rgba(255,255,255,0.1); border-radius: 10px; overflow: hidden; }}
            .sc-bar-fill {{ height: 100%; border-radius: 10px; transition: width 1.5s ease-out; width: 0%; }}
            .c-safe {{ background: linear-gradient(90deg, #00d4ff, #00ff88); box-shadow: 0 0 10px #00ff88; }}
            .c-acc {{ background: linear-gradient(90deg, #7c3aed, #00d4ff); box-shadow: 0 0 10px #00d4ff; }}
            .c-sus {{ background: linear-gradient(90deg, #22c55e, #84cc16); box-shadow: 0 0 10px #22c55e; }}
            .c-walk {{ background: linear-gradient(90deg, #f59e0b, #fbbf24); box-shadow: 0 0 10px #f59e0b; }}
            </style>
            
            <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-top: 24px; margin-bottom: 40px;">
                <div class="score-card">
                    <div class="sc-title"><span>🛡️ Safety Score</span><span style="color:#00ff88;">Excellent</span></div>
                    <div class="sc-value">{s_safety}<span style="font-size:1rem;color:#64748b;">/100</span></div>
                    <div class="sc-bar-bg"><div class="sc-bar-fill c-safe" id="b-safe"></div></div>
                </div>
                <div class="score-card">
                    <div class="sc-title"><span>🚶 Accessibility</span><span style="color:#00d4ff;">High</span></div>
                    <div class="sc-value">{s_access}<span style="font-size:1rem;color:#64748b;">/100</span></div>
                    <div class="sc-bar-bg"><div class="sc-bar-fill c-acc" id="b-acc"></div></div>
                </div>
                <div class="score-card">
                    <div class="sc-title"><span>🌿 Sustainability</span><span style="color:#22c55e;">Green</span></div>
                    <div class="sc-value">{s_sustain}<span style="font-size:1rem;color:#64748b;">/100</span></div>
                    <div class="sc-bar-bg"><div class="sc-bar-fill c-sus" id="b-sus"></div></div>
                </div>
                <div class="score-card">
                    <div class="sc-title"><span>👟 Walkability</span><span style="color:#f59e0b;">Premium</span></div>
                    <div class="sc-value">{s_walk}<span style="font-size:1rem;color:#64748b;">/100</span></div>
                    <div class="sc-bar-bg"><div class="sc-bar-fill c-walk" id="b-walk"></div></div>
                </div>
            </div>
            
            <script>
            setTimeout(() => {{
                document.getElementById('b-safe').style.width = '{s_safety}%';
                document.getElementById('b-acc').style.width = '{s_access}%';
                document.getElementById('b-sus').style.width = '{s_sustain}%';
                document.getElementById('b-walk').style.width = '{s_walk}%';
            }}, 3500); // Wait for cinematic loading screen (approx 3.6s)
            </script>
            """
            components.html(cards_html, height=200, scrolling=False)

            # ── REDESIGN BUDGET ESTIMATOR ────────────────────────────────────
            st.markdown("<hr style='border-color:rgba(255,255,255,0.07);margin:30px 0 20px;'>", unsafe_allow_html=True)
            st.markdown("""
<div style="display:flex;align-items:center;gap:12px;margin-bottom:20px;">
  <div style="font-size:1.4rem;">💰</div>
  <div>
    <div style="font-family:'Space Grotesk',sans-serif;font-size:1.1rem;font-weight:800;color:#fff;letter-spacing:1px;">REDESIGN COST ESTIMATOR</div>
    <div style="font-size:0.8rem;color:#64748b;margin-top:2px;">CPWD DSR 2023 · IRC:103 · Class C Estimate ±25%</div>
  </div>
</div>
""", unsafe_allow_html=True)

            c_man, c_auto = st.columns([4, 6])

            with c_man:
                st.markdown("<div style='color:#00d4ff;font-weight:700;margin-bottom:10px;font-family:\"Space Grotesk\",sans-serif;'>⚙️ PROJECT PARAMETERS</div>", unsafe_allow_html=True)

                # ── KM input with 10 km cap ──
                man_len_km = st.slider(
                    "Street Length (km)", min_value=0.1, max_value=10.0,
                    value=0.5, step=0.1,
                    help="Total length of road stretch to be redesigned. Max 10 km per project."
                )
                man_len = man_len_km * 1000   # convert to metres for the estimator

                man_width = st.slider("Road Width (m)", min_value=5, max_value=40, value=14,
                                      help="Total carriageway + footpath width")
                man_city = st.selectbox("City Tier", ["Bangalore", "Mumbai", "Delhi", "Hyderabad", "Tier-2 City"], index=0)

                # ── Feature map — only valid FEATURE_COST_MAP keys ──
                budget_feature_map = {
                    "1": ["Road Markings", "Traffic Calming", "Smart Sidewalks", "Tactile Paving", "Universal Ramps"],
                    "2": ["Bike Lanes", "Smart Lighting", "Green Corridors", "Public Seating", "EV Charging Stations"],
                    "3": ["Smart Sidewalks", "Trees & Landscaping", "Tactile Paving", "Traffic Calming", "Rain Gardens"],
                    "4": ["Road Markings", "Universal Ramps", "Smart Lighting", "IoT Sensors", "Smart Sidewalks"],
                    "5": ["Smart Sidewalks", "Smart Traffic Signals", "Universal Ramps", "IoT Sensors", "Drainage Upgrades"],
                    "6": ["Traffic Calming", "Bike Lanes", "Green Corridors", "Smart Lighting", "Road Markings"],
                }
                default_features = budget_feature_map.get(stem, ["Road Markings", "Smart Sidewalks", "Smart Lighting"])
                
                valid_features = st.multiselect(
                    "Include Dynamic Infrastructure Features",
                    options=list(FEATURE_COST_MAP.keys()),
                    default=default_features,
                    help="Add or remove features to see how the budget and Social ROI recalculates dynamically."
                )

                # Summary chip
                st.markdown(f"""
<div style="margin-top:16px;background:rgba(0,212,255,0.06);border:1px solid rgba(0,212,255,0.25);
border-radius:10px;padding:12px 16px;font-size:0.85rem;color:#94a3b8;line-height:1.8;">
  📏 <b style="color:#00d4ff">{man_len_km:.1f} km</b> &nbsp;×&nbsp;
  <b style="color:#00d4ff">{man_width} m</b> wide<br>
  🏙️ City tier: <b style="color:#00d4ff">{man_city}</b><br>
  ✦ <span style="color:#00ff88;font-weight:700;">{len(valid_features)} Features Included</span>
</div>
""", unsafe_allow_html=True)

            with c_auto:
                st.markdown("<div style='color:#00ff88;font-weight:700;margin-bottom:10px;font-family:\"Space Grotesk\",sans-serif;'>📊 COST BREAKDOWN</div>", unsafe_allow_html=True)

                budget = estimate_project_budget(
                    selected_features=valid_features,
                    road_length_m=man_len,
                    total_road_area_m2=(man_len * man_width),
                    city=man_city,
                )

                total = budget['grand_total_inr']
                per_km_inr = total / man_len_km if man_len_km > 0 else 0

                # Top total + per-km banner
                st.markdown(f"""
<div style="background:linear-gradient(135deg,rgba(0,255,136,0.08),rgba(0,212,255,0.08));
border:1px solid rgba(0,255,136,0.3);border-radius:12px;padding:16px 20px;
display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
  <div>
    <div style="font-size:0.7rem;color:#64748b;letter-spacing:2px;text-transform:uppercase;margin-bottom:4px;">Total Project Cost</div>
    <div style="font-size:2rem;font-weight:900;color:#00ff88;font-family:'Space Grotesk',sans-serif;
    text-shadow:0 0 15px rgba(0,255,136,0.4);">{format_inr(total)}</div>
  </div>
  <div style="text-align:right;">
    <div style="font-size:0.7rem;color:#64748b;letter-spacing:2px;text-transform:uppercase;margin-bottom:4px;">Per Kilometre</div>
    <div style="font-size:1.3rem;font-weight:800;color:#00d4ff;font-family:'Space Grotesk',sans-serif;">{format_inr(int(per_km_inr))}</div>
    <div style="font-size:0.7rem;color:#475569;margin-top:2px;">{man_len_km:.1f} km stretch</div>
  </div>
</div>
""", unsafe_allow_html=True)

                # Line items
                rows_html = ""
                item_colors = {"Material":"#00d4ff","Labor":"#7c3aed","Smart Infra":"#f59e0b","Greenery":"#22c55e"}
                line_items_display = [
                    ("🏗️ Material & Construction", budget['material_inr'],  "#00d4ff"),
                    ("👷 Labor & Execution",        budget['labor_inr'],     "#7c3aed"),
                    ("📡 Smart Infra (IoT/Solar)",  budget['smart_infra_inr'],"#f59e0b"),
                    ("🌳 Greenery & Landscaping",   budget['greenery_inr'],  "#22c55e"),
                    ("📋 Contingency 10%",          budget['contingency_inr'],"#94a3b8"),
                    ("🧾 GST 18%",                  budget['gst_inr'],       "#64748b"),
                ]
                for lbl, val, col in line_items_display:
                    pct = (val / total * 100) if total > 0 else 0
                    rows_html += f"""
<div style="display:flex;justify-content:space-between;align-items:center;
padding:8px 0;border-bottom:1px solid rgba(255,255,255,0.04);">
  <span style="color:#94a3b8;font-size:0.88rem;">{lbl}</span>
  <div style="display:flex;align-items:center;gap:10px;">
    <span style="font-size:0.7rem;color:#475569;width:34px;text-align:right;">{pct:.0f}%</span>
    <span style="color:{col};font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:0.92rem;width:90px;text-align:right;">{format_inr(val)}</span>
  </div>
</div>"""
                st.markdown(f"<div style='background:rgba(3,7,18,0.6);border:1px solid rgba(255,255,255,0.07);border-radius:10px;padding:14px 18px;margin-bottom:14px;'>{rows_html}</div>", unsafe_allow_html=True)

                # Features included tag list
                tag_html = "".join([f"<span style='background:rgba(0,212,255,0.1);border:1px solid rgba(0,212,255,0.3);color:#00d4ff;font-size:0.72rem;font-weight:700;padding:3px 10px;border-radius:20px;margin:2px;display:inline-block;'>{f}</span>" for f in valid_features])
                st.markdown(f"<div style='margin-bottom:16px;'><div style='font-size:0.72rem;color:#475569;margin-bottom:6px;text-transform:uppercase;letter-spacing:1px;'>Included Features</div>{tag_html}</div>", unsafe_allow_html=True)

            # ── Pie chart + Social ROI — full width below ──
            pie_col, roi_col = st.columns([1, 1])

            with pie_col:
                labels, values, colors = get_budget_pie_data(budget)
                fig_pie = go.Figure(go.Pie(
                    labels=labels, values=values,
                    marker_colors=colors,
                    hole=0.55,
                    textinfo='label+percent',
                    textfont=dict(family="Space Grotesk", size=11, color="#cbd5e1"),
                    hovertemplate='<b>%{label}</b><br>%{customdata}<extra></extra>',
                    customdata=[format_inr(v) for v in values],
                ))
                fig_pie.add_annotation(
                    text=f"<b>{format_inr(total)}</b>",
                    x=0.5, y=0.5, showarrow=False,
                    font=dict(size=13, color="#00ff88", family="Space Grotesk"),
                )
                fig_pie.update_layout(
                    showlegend=True,
                    legend=dict(font=dict(color="#94a3b8", size=10), bgcolor="rgba(0,0,0,0)"),
                    paper_bgcolor="rgba(3,7,18,0.6)",
                    margin=dict(t=20, b=10, l=10, r=10),
                    height=260,
                )
                st.markdown("<div style='border:1px solid rgba(255,255,255,0.07);border-radius:10px;overflow:hidden;'>", unsafe_allow_html=True)
                st.plotly_chart(fig_pie, use_container_width=True)
                st.markdown("</div>", unsafe_allow_html=True)

            with roi_col:
                st.markdown("<div style='color:#a78bfa;font-weight:700;margin-bottom:10px;font-family:\"Space Grotesk\",sans-serif;margin-top:4px;'>📈 SOCIAL RETURN ON INVESTMENT</div>", unsafe_allow_html=True)
                _roi = calculate_social_roi(
                    before_danger=7.5,   # representative unsafe street before redesign
                    after_danger=2.2,    # post-IRC:103 redesign
                    street_length_km=man_len_km,
                    total_cost_inr=total,
                )
                roi_items = [
                    ("🚑 Injuries Prevented / Year", f"~{_roi['injuries_prevented_per_year']}", "#f59e0b"),
                    ("💊 DALYs Prevented / Year",    f"{_roi['dalys_prevented_per_year']}", "#00d4ff"),
                    ("💰 Economic Value (20 yr)",    format_inr(_roi['total_economic_value_inr']), "#00ff88"),
                    ("📊 Govt ROI",                  f"{_roi['roi_ratio']}× per ₹1 invested", "#a78bfa"),
                ]
                for lbl, val, col in roi_items:
                    st.markdown(f"""
<div style="background:rgba(3,7,18,0.6);border:1px solid rgba(255,255,255,0.07);
border-radius:8px;padding:10px 14px;margin-bottom:8px;display:flex;justify-content:space-between;align-items:center;">
  <span style="color:#94a3b8;font-size:0.85rem;">{lbl}</span>
  <span style="color:{col};font-weight:800;font-family:'Space Grotesk',sans-serif;font-size:0.92rem;">{val}</span>
</div>""", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size:0.7rem;color:#334155;margin-top:6px;'>_{_roi['methodology']}_</div>", unsafe_allow_html=True)

            st.markdown(f"<div style='font-size:0.72rem;color:#334155;margin-top:8px;text-align:center;'>Class C Estimate ±25% &nbsp;·&nbsp; CPWD DSR 2023 &nbsp;·&nbsp; IRC:103 &nbsp;·&nbsp; Rates for {man_city}</div>", unsafe_allow_html=True)


        else:
            # Unknown file — fallback
            st.image(before_bytes, caption=f"Uploaded: {demo_upload.name}", use_container_width=True)
            st.info("💡 For the instant AI demo, upload **1.jpeg to 6.jpeg** from the `imagesbefaft/input` folder.")



# ════════════════════════════════════════════════════════════════════════════════
# MODULE 4b — DYNAMIC STREET GEOMETRY OPTIMIZER
# ════════════════════════════════════════════════════════════════════════════════
elif "Geometry" in page:
    # ── PREMIUM UI/UX HEADER ────────────────────────────────────────────
    st.markdown("""
<div style="background: linear-gradient(135deg, rgba(245,158,11,0.06) 0%, rgba(0,255,136,0.06) 100%);
            border: 1px solid rgba(245,158,11,0.2); border-radius: 16px; padding: 32px; margin-bottom: 32px;
            box-shadow: 0 12px 40px rgba(0,0,0,0.3); backdrop-filter: blur(12px); position: relative; overflow: hidden; display: flex; align-items: center; justify-content: space-between;">
  <div style="position: absolute; top: -50%; left: -10%; width: 50%; height: 200%; 
              background: radial-gradient(circle, rgba(245,158,11,0.1) 0%, transparent 70%); transform: rotate(30deg);"></div>
  <div style="position: relative; z-index: 1; flex: 1;">
    <div style="display:flex; align-items: center; gap: 12px; margin-bottom: 12px;">
      <span style="background: rgba(245,158,11,0.15); border: 1px solid rgba(245,158,11,0.4); color: #f59e0b; 
                   padding: 6px 14px; border-radius: 30px; font-size: 0.65rem; font-weight: 800; letter-spacing: 2px; text-transform: uppercase;">
        <span style="display:inline-block; width:6px; height:6px; background:#00ff88; border-radius:50%; margin-right:6px; box-shadow:0 0 8px #00ff88; animation: pulse 2s infinite;"></span>
        Engineering
      </span>
      <span style="color: #64748b; font-size: 0.8rem; letter-spacing: 2px; text-transform: uppercase; font-weight: 700;">Geometry Optimizer</span>
    </div>
    <h1 style="margin: 0 0 12px 0; padding: 0; font-family: 'Space Grotesk', sans-serif; font-size: 2.5rem; font-weight: 900; letter-spacing: -1px; line-height: 1.1;">
      <span style="color: #fff; text-shadow: 0 0 20px rgba(255,255,255,0.1);">Sustainable Street<br></span>
      <span style="background: linear-gradient(90deg, #f59e0b, #00ff88); -webkit-background-clip: text; -webkit-text-fill-color: transparent;"> Allocation Engine</span>
    </h1>
    <div style="color: #cbd5e1; font-size: 1rem; font-weight: 400; line-height: 1.6; max-width: 90%; margin-bottom: 0;">
      NACTO-compliant AI engine that intelligently reallocates road space — reducing vehicle dominance and maximising pedestrian safety.
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

    names = df["name"].tolist()
    st.markdown("<div style='color:#f59e0b; font-weight:700; margin-bottom:8px; font-size:0.85rem; letter-spacing:1px; font-family:\"Space Grotesk\",sans-serif;'>🎯 SELECT INTERSECTION NODE</div>", unsafe_allow_html=True)
    sel = st.selectbox("", names, key="geo_sel", label_visibility="collapsed")
    row = df[df["name"] == sel].iloc[0]

    st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:30px 0;'>", unsafe_allow_html=True)

    # ── Two column layout: sliders | live output ──────────────────────────
    ctrl_col, out_col = st.columns([4, 6])

    with ctrl_col:
        st.markdown("<div class='metric-label' style='color:#00d4ff; margin-bottom:15px;'>🎛️ STREET GEOMETRY CONTROLS</div>", unsafe_allow_html=True)

        st.markdown('<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,212,255,0.2); border-radius:12px; padding:20px; box-shadow:0 8px 32px rgba(0,0,0,0.2);">', unsafe_allow_html=True)
        road_w   = st.slider("Total Road Width (m)",      4.0,  40.0, float(row.get("road_width", 14.0)), 0.5)
        num_ln   = st.slider("Number of Vehicle Lanes",   1,    8,    int(row.get("num_lanes", 4)))
        sw_w     = st.slider("Current Sidewalk Width (m)",0.5,  5.0,  float(row.get("sidewalk_width", 1.2)), 0.1)
        spd      = st.slider("Vehicle Speed (km/h)",      20,   80,   int(row.get("vehicle_speed", 50)))
        grn      = st.slider("Green Cover (%)",           0,    50,   int(row.get("green_cover_pct", 5)))
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("<div class='metric-label' style='color:#00ff88; margin-top:24px; margin-bottom:15px;'>🎯 AI OPTIMIZATION TARGETS</div>", unsafe_allow_html=True)
        st.markdown('<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,255,136,0.2); border-radius:12px; padding:20px; box-shadow:0 8px 32px rgba(0,0,0,0.2);">', unsafe_allow_html=True)
        t_lanes  = st.slider("Target Lanes",              1,    8,    max(1, int(row.get("num_lanes",4))-1))
        t_sw     = st.slider("Target Sidewalk Width (m)", 1.0,  6.0,  3.0, 0.1)
        t_cycle  = st.slider("Target Cycling Lane (m)",   0.0,  3.0,  2.0, 0.1)
        t_trees  = st.slider("Trees to Plant",            0,    20,   4)

        ped_density = st.selectbox("Pedestrian Density Zone", ["low", "medium", "high"],
                                   index=["low","medium","high"].index("medium"))
        has_parking = st.toggle("Has Parking Lane", False)
        st.markdown('</div>', unsafe_allow_html=True)

    # ── Run optimizer live ─────────────────────────────────────────────────
    geom = optimize_street_geometry(
        road_width_m      = road_w,
        num_lanes         = num_ln,
        sidewalk_width_m  = sw_w,
        has_cycling       = False,
        has_parking       = has_parking,
        vehicle_speed     = float(spd),
        pedestrian_density= ped_density,
        target_lanes      = t_lanes,
        target_sidewalk_m = t_sw,
        target_cycling_m  = t_cycle,
        target_trees      = t_trees,
    )
    g_b = geom["before"]
    g_a = geom["after"]
    g_g = geom["gains"]

    # Urban DNA score (before + after)
    dna_before = compute_urban_dna(
        row["danger_score"], row["accessibility_score"],
        row["sustainability_score"], row["walkability_index"], 0, 0)
    dna_after = compute_urban_dna(
        max(1, row["danger_score"] - g_g["danger_reduction"]),
        min(100, row["accessibility_score"] + g_g["access_gain"]),
        min(100, row["sustainability_score"] + g_g["sustain_gain"]),
        min(100, row["walkability_index"]    + g_g["walk_gain"]),
        g_a["cycling_m"], g_a["trees_added"])

    with out_col:
        # ── Urban DNA Score ─────────────────────────────────────────────────
        st.markdown("<div class='metric-label' style='color:#7c3aed; margin-bottom:12px;'>🧬 URBAN DNA SCORE</div>", unsafe_allow_html=True)
        dna_color = "#00ff88" if dna_after["overall"] >= 70 else "#f59e0b" if dna_after["overall"] >= 50 else "#ff3b5c"
        st.markdown(f"""
<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(124,58,237,0.3); border-radius:16px; padding:24px; box-shadow:0 8px 32px rgba(0,0,0,0.2);">
<div style="display:flex; gap:16px; margin-bottom:24px;">
<div style="flex:1; background:rgba(255,59,92,0.08); border:1px solid rgba(255,59,92,0.3); border-radius:12px; padding:20px; text-align:center; box-shadow:inset 0 0 20px rgba(255,59,92,0.05);">
<div class="metric-label" style="color:#ff3b5c; margin-bottom:8px;">BEFORE</div>
<div class="mono" style="font-size:2.5rem; color:#ff3b5c; font-weight:800; text-shadow:0 0 15px rgba(255,59,92,0.4);">{dna_before['overall']}</div>
<div style="font-size:0.8rem; color:#94a3b8; font-weight:700; margin-top:4px;">{dna_before['grade']}</div>
</div>
<div style="display:flex; align-items:center; color:#64748b; font-size:2rem; font-weight:300;">→</div>
<div style="flex:1; background:rgba(0,255,136,0.08); border:1px solid {dna_color}55; border-radius:12px; padding:20px; text-align:center; box-shadow:inset 0 0 20px {dna_color}22;">
<div class="metric-label" style="color:{dna_color}; margin-bottom:8px;">AFTER</div>
<div class="mono" style="font-size:2.5rem; color:{dna_color}; font-weight:800; text-shadow:0 0 15px {dna_color}55;">{dna_after['overall']}</div>
<div style="font-size:0.8rem; color:#94a3b8; font-weight:700; margin-top:4px;">{dna_after['grade']}</div>
</div>
</div>
""", unsafe_allow_html=True)

        # DNA breakdown bars
        dims = [("Safety", dna_before["safety"], dna_after["safety"], "#ff3b5c"),
                ("Accessibility", dna_before["accessibility"], dna_after["accessibility"], "#00d4ff"),
                ("Sustainability", dna_before["sustainability"], dna_after["sustainability"], "#00ff88"),
                ("Mobility", dna_before["mobility"], dna_after["mobility"], "#7c3aed"),
                ("Walkability", dna_before["walkability"], dna_after["walkability"], "#f59e0b")]
        for dim_name, d_bef, d_aft, d_col in dims:
            st.markdown(f"""
<div style="margin-bottom:12px;">
<div style="display:flex; justify-content:space-between; margin-bottom:6px;">
<span style="font-size:0.8rem; font-weight:700; letter-spacing:1px; color:#cbd5e1; text-transform:uppercase;">{dim_name}</span>
<span class="mono" style="font-size:0.85rem; font-weight:700; color:{d_col};">{d_bef:.0f} → {d_aft:.0f}</span>
</div>
<div style="background:rgba(255,255,255,0.05); border-radius:6px; height:8px; overflow:hidden;">
<div style="width:{d_aft:.0f}%; height:100%; background:{d_col}; border-radius:6px; transition:width 0.5s; box-shadow:0 0 10px {d_col};"></div>
</div>
</div>
""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # ── Geometry Comparison Table ──────────────────────────────────────────
    st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:30px 0;'>", unsafe_allow_html=True)
    st.markdown("<div class='metric-label' style='margin-bottom:16px; color:#00d4ff;'>📊 STREET SPACE REALLOCATION</div>", unsafe_allow_html=True)

    g1, g2, g3, g4, g5, g6 = st.columns(6)
    g1.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,212,255,0.2); border-radius:12px; padding:16px; text-align:center; box-shadow:0 4px 15px rgba(0,0,0,0.2);"><div class="metric-label" style="font-size:0.65rem; margin-bottom:8px;">LANES</div><div style="color:#ff3b5c;font-size:1.6rem;font-weight:800;" class="mono">{g_b["num_lanes"]}</div><div style="color:#64748b;font-size:0.8rem; margin:4px 0;">↓</div><div style="color:#00ff88;font-size:1.6rem;font-weight:800;text-shadow:0 0 10px rgba(0,255,136,0.3);" class="mono">{g_a["num_lanes"]}</div></div>', unsafe_allow_html=True)
    g2.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,212,255,0.2); border-radius:12px; padding:16px; text-align:center; box-shadow:0 4px 15px rgba(0,0,0,0.2);"><div class="metric-label" style="font-size:0.65rem; margin-bottom:8px;">SIDEWALK</div><div style="color:#ff3b5c;font-size:1.6rem;font-weight:800;" class="mono">{g_b["sidewalk_m"]}m</div><div style="color:#64748b;font-size:0.8rem; margin:4px 0;">↓</div><div style="color:#00ff88;font-size:1.6rem;font-weight:800;text-shadow:0 0 10px rgba(0,255,136,0.3);" class="mono">{g_a["sidewalk_m"]}m</div></div>', unsafe_allow_html=True)
    g3.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,212,255,0.2); border-radius:12px; padding:16px; text-align:center; box-shadow:0 4px 15px rgba(0,0,0,0.2);"><div class="metric-label" style="font-size:0.65rem; margin-bottom:8px;">CYCLE LANE</div><div style="color:#ff3b5c;font-size:1.6rem;font-weight:800;" class="mono">{g_b.get("cycling_m",0)}m</div><div style="color:#64748b;font-size:0.8rem; margin:4px 0;">↓</div><div style="color:#00d4ff;font-size:1.6rem;font-weight:800;text-shadow:0 0 10px rgba(0,212,255,0.3);" class="mono">{g_a["cycling_m"]}m</div></div>', unsafe_allow_html=True)
    g4.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,212,255,0.2); border-radius:12px; padding:16px; text-align:center; box-shadow:0 4px 15px rgba(0,0,0,0.2);"><div class="metric-label" style="font-size:0.65rem; margin-bottom:8px;">TREES</div><div style="color:#ff3b5c;font-size:1.6rem;font-weight:800;" class="mono">0</div><div style="color:#64748b;font-size:0.8rem; margin:4px 0;">↓</div><div style="color:#00ff88;font-size:1.6rem;font-weight:800;text-shadow:0 0 10px rgba(0,255,136,0.3);" class="mono">+{g_a["trees_added"]}</div></div>', unsafe_allow_html=True)
    g5.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,212,255,0.2); border-radius:12px; padding:16px; text-align:center; box-shadow:0 4px 15px rgba(0,0,0,0.2);"><div class="metric-label" style="font-size:0.65rem; margin-bottom:8px;">VEH SPACE</div><div style="color:#ff3b5c;font-size:1.6rem;font-weight:800;" class="mono">{g_b["vehicle_space_pct"]:.0f}%</div><div style="color:#64748b;font-size:0.8rem; margin:4px 0;">↓</div><div style="color:#00ff88;font-size:1.6rem;font-weight:800;text-shadow:0 0 10px rgba(0,255,136,0.3);" class="mono">{g_a["vehicle_space_pct"]:.0f}%</div></div>', unsafe_allow_html=True)
    g6.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,212,255,0.2); border-radius:12px; padding:16px; text-align:center; box-shadow:0 4px 15px rgba(0,0,0,0.2);"><div class="metric-label" style="font-size:0.65rem; margin-bottom:8px;">CO₂/DAY</div><div style="color:#64748b;font-size:1.6rem;font-weight:800;" class="mono">–</div><div style="color:#64748b;font-size:0.8rem; margin:4px 0;">↓</div><div style="color:#00ff88;font-size:1.6rem;font-weight:800;text-shadow:0 0 10px rgba(0,255,136,0.3);" class="mono">-{g_g["carbon_saved_day"]}kg</div></div>', unsafe_allow_html=True)

    # ── Live Blueprint ─────────────────────────────────────────────────────
    st.markdown("<div class='metric-label' style='margin-top:30px; margin-bottom:16px; color:#a78bfa;'>🗺️ LIVE OPTIMIZED BLUEPRINT</div>", unsafe_allow_html=True)
    bp_mode_geo = st.radio("Blueprint View", ["⚠️ CURRENT STATE", "✅ OPTIMIZED DESIGN"], horizontal=True, label_visibility="collapsed", key="geo_bp")
    show_opt = "OPTIMIZED" in bp_mode_geo

    # Build a pseudo 'after' dict for blueprint if optimized
    fake_after = None
    if show_opt:
        fake_after = {
            "redesigned_danger":       max(1.0, row["danger_score"] - g_g["danger_reduction"]),
            "redesigned_sustainability":min(100, row["sustainability_score"] + g_g["sustain_gain"]),
            "redesigned_accessibility":min(100, row["accessibility_score"] + g_g["access_gain"]),
        }

    svg = generate_blueprint_svg(row.to_dict(), fake_after, geom if show_opt else None)
    components.html(f'<div style="background:#030712;padding:12px;border-radius:12px;border:1px solid rgba(0,212,255,0.12);">{svg}</div>', height=510, scrolling=False)

    # ── NACTO Compliance ───────────────────────────────────────────────────
    st.markdown("<hr style='border-color:rgba(255,255,255,0.07); margin:20px 0;'>", unsafe_allow_html=True)
    st.markdown("<div class='metric-label' style='margin-bottom:12px;'>⚖️ NACTO / ADA COMPLIANCE AUDIT</div>", unsafe_allow_html=True)

    violations = check_nacto_compliance(row.to_dict())
    if violations:
        for v in violations:
            sev_color = "#ff3b5c" if v["severity"]=="CRITICAL" else "#f59e0b" if v["severity"]=="HIGH" else "#64748b"
            st.markdown(f"""
            <div style="display:flex; align-items:flex-start; gap:12px; background:rgba(255,255,255,0.02);
                        border-left:3px solid {sev_color}; padding:10px 14px; margin-bottom:6px; border-radius:0 8px 8px 0;">
                <span style="color:{sev_color}; font-size:0.7rem; font-weight:700; padding:2px 6px; border-radius:4px; background:{sev_color}22; white-space:nowrap;">{v['severity']}</span>
                <div>
                    <div style="color:#e2e8f0; font-size:0.85rem; font-weight:600;">{v['issue']}</div>
                    <div style="color:#00ff88; font-size:0.78rem; margin-top:3px;">✦ Fix: {v['fix']}</div>
                    <div style="color:#334155; font-size:0.7rem; margin-top:2px;">Standard: {v['standard']}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.success("✅ All NACTO compliance checks passed for this intersection.")

    # ── AI Reasoning ──────────────────────────────────────────────────────
    if geom["reasoning"]:
        st.markdown("<div class='metric-label' style='margin-top:15px; margin-bottom:10px;'>🧠 AI OPTIMIZATION REASONING</div>", unsafe_allow_html=True)
        for r_txt in geom["reasoning"]:
            st.markdown(f"<div style='background:rgba(0,212,255,0.04); border-left:2px solid #00d4ff44; padding:8px 12px; margin-bottom:5px; border-radius:0 6px 6px 0; font-size:0.85rem; color:#94a3b8;'>{r_txt}</div>", unsafe_allow_html=True)

    # ── REAL BUDGET PLAN (Based on Geometry) ─────────────────────────────
    st.markdown("<hr style='border-color:rgba(255,255,255,0.07); margin:30px 0 20px;'>", unsafe_allow_html=True)
    st.markdown("<div class='metric-label' style='margin-bottom:16px; color:#f59e0b;'>💰 GEOMETRY BUDGET ESTIMATOR</div>", unsafe_allow_html=True)
    
    bg_col1, bg_col2 = st.columns([3, 7])
    
    with bg_col1:
        st.markdown("<div style='color:#cbd5e1; font-size:0.9rem; margin-bottom:12px;'>Set Project Length</div>", unsafe_allow_html=True)
        geo_len_km = st.slider("Street Length (km)", 0.1, 10.0, 0.8, 0.1, key="geo_len")
        geo_city   = st.selectbox("City Tier", ["metro", "tier-2"], index=0, key="geo_city")
        
        st.markdown("""
<div style="background:rgba(245,158,11,0.08); border:1px solid rgba(245,158,11,0.3); border-radius:8px; padding:12px; margin-top:20px; font-size:0.8rem; color:#cbd5e1;">
  <b>Transparent Pricing</b><br>
  Costs are derived directly from your optimized lane width, footpath area, and cycle track geometry using Govt CPWD DSR 2023 rates.
</div>
""", unsafe_allow_html=True)

    with bg_col2:
        budget_geom = {
            'footpath_width': g_a.get("sidewalk_m", 1.5) / 2,  # per side
            'cycle_lane_width': g_a.get("cycling_m", 0) / 2,
            'green_buffer_width': 1.0 if g_a.get("trees_added", 0) > 0 else 0,
            'vehicle_lanes': g_a.get("num_lanes", 4),
            'lane_width': 3.0,
        }
        
        geo_budget = calculate_budget(geo_len_km * 1000, budget_geom, geo_city)
        
        st.markdown(f"""
<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(245,158,11,0.2); border-radius:12px; padding:20px; display:flex; justify-content:space-between; align-items:center; margin-bottom:16px;">
  <div>
    <div style="font-size:0.75rem; color:#94a3b8; text-transform:uppercase; letter-spacing:1px; margin-bottom:4px;">Total Estimated Cost</div>
    <div style="font-size:2rem; font-weight:900; color:#00ff88; font-family:'Space Grotesk',sans-serif;">{format_inr(geo_budget['total'])}</div>
  </div>
  <div style="text-align:right;">
    <div style="font-size:0.75rem; color:#94a3b8; text-transform:uppercase; letter-spacing:1px; margin-bottom:4px;">Cost Per Kilometre</div>
    <div style="font-size:1.4rem; font-weight:800; color:#f59e0b; font-family:'Space Grotesk',sans-serif;">{format_inr(geo_budget['per_km_low'])} - {format_inr(geo_budget['per_km_high'])}</div>
    <div style="font-size:0.7rem; color:#64748b; margin-top:2px;">(Based on ±15% variance)</div>
  </div>
</div>
""", unsafe_allow_html=True)

        li_html = ""
        for item_name, item_val in geo_budget['line_items'].items():
            if item_val > 0:
                li_html += f"""
<div style="display:flex; justify-content:space-between; padding:8px 0; border-bottom:1px solid rgba(255,255,255,0.05);">
  <span style="font-size:0.85rem; color:#cbd5e1;">{item_name}</span>
  <span style="font-size:0.9rem; font-weight:700; color:#00d4ff; font-family:'Space Grotesk',sans-serif;">{format_inr(item_val)}</span>
</div>
"""
        li_html += f"""
<div style="display:flex; justify-content:space-between; padding:8px 0; border-bottom:1px solid rgba(255,255,255,0.05);">
  <span style="font-size:0.85rem; color:#94a3b8;">Contingency (10%)</span>
  <span style="font-size:0.9rem; font-weight:700; color:#94a3b8; font-family:'Space Grotesk',sans-serif;">{format_inr(geo_budget['contingency'])}</span>
</div>
<div style="display:flex; justify-content:space-between; padding:8px 0; border-bottom:1px solid rgba(255,255,255,0.05);">
  <span style="font-size:0.85rem; color:#94a3b8;">GST (18%)</span>
  <span style="font-size:0.9rem; font-weight:700; color:#94a3b8; font-family:'Space Grotesk',sans-serif;">{format_inr(geo_budget['gst'])}</span>
</div>
"""
        st.markdown(f"<div style='background:rgba(255,255,255,0.02); border:1px solid rgba(255,255,255,0.05); border-radius:10px; padding:16px;'>{li_html}</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size:0.7rem; color:#64748b; margin-top:8px; text-align:center;'>{geo_budget['note']}</div>", unsafe_allow_html=True)




# ════════════════════════════════════════════════════════════════════════════════
# MODULE 5 — AI BLUEPRINT GENERATOR
# ════════════════════════════════════════════════════════════════════════════════
elif "Blueprint" in page:
    # ── PREMIUM UI/UX HEADER ────────────────────────────────────────────
    st.markdown("""
<div style="background: linear-gradient(135deg, rgba(124,58,237,0.06) 0%, rgba(0,212,255,0.06) 100%);
            border: 1px solid rgba(124,58,237,0.2); border-radius: 16px; padding: 32px; margin-bottom: 32px;
            box-shadow: 0 12px 40px rgba(0,0,0,0.3); backdrop-filter: blur(12px); position: relative; overflow: hidden; display: flex; align-items: center; justify-content: space-between;">
  <div style="position: absolute; top: -50%; right: -10%; width: 50%; height: 200%; 
              background: radial-gradient(circle, rgba(124,58,237,0.1) 0%, transparent 70%); transform: rotate(-30deg);"></div>
  <div style="position: relative; z-index: 1; flex: 1;">
    <div style="display:flex; align-items: center; gap: 12px; margin-bottom: 12px;">
      <span style="background: rgba(124,58,237,0.15); border: 1px solid rgba(124,58,237,0.4); color: #c4b5fd; 
                   padding: 6px 14px; border-radius: 30px; font-size: 0.65rem; font-weight: 800; letter-spacing: 2px; text-transform: uppercase;">
        <span style="display:inline-block; width:6px; height:6px; background:#a78bfa; border-radius:50%; margin-right:6px; box-shadow:0 0 8px #a78bfa; animation: pulse 2s infinite;"></span>
        Blueprint Engine
      </span>
      <span style="color: #64748b; font-size: 0.8rem; letter-spacing: 2px; text-transform: uppercase; font-weight: 700;">Urban Planning Module</span>
    </div>
    <h1 style="margin: 0 0 12px 0; padding: 0; font-family: 'Space Grotesk', sans-serif; font-size: 2.5rem; font-weight: 900; letter-spacing: -1px; line-height: 1.1;">
      <span style="color: #fff; text-shadow: 0 0 20px rgba(255,255,255,0.1);">Generate Sustainable<br></span>
      <span style="background: linear-gradient(90deg, #a78bfa, #00d4ff); -webkit-background-clip: text; -webkit-text-fill-color: transparent;"> Urban Cross-Sections</span>
    </h1>
    <div style="color: #cbd5e1; font-size: 1rem; font-weight: 400; line-height: 1.6; max-width: 90%; margin-bottom: 0;">
      Instantly generate dynamic blueprints, redesign flowcharts, and UN SDG impact intelligence for any high-risk intersection in the city.
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

    names = df["name"].tolist()
    st.markdown("<div style='color:#00d4ff; font-weight:700; margin-bottom:8px; font-size:0.85rem; letter-spacing:1px; font-family:\"Space Grotesk\",sans-serif;'>🎯 SELECT TARGET INTERSECTION</div>", unsafe_allow_html=True)
    sel = st.selectbox("", names, label_visibility="collapsed")
    row = df[df["name"] == sel].iloc[0]

    after_key = f"after_{row['id']}"
    if after_key not in st.session_state:
        after = apply_redesign(row)
        gains = compute_sustainability_gains(row.to_dict(), after)
        st.session_state[after_key] = after
        st.session_state[f"gains_{row['id']}"] = gains
    after = st.session_state[after_key]
    gains = st.session_state[f"gains_{row['id']}"]

    st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:30px 0;'>", unsafe_allow_html=True)
    
    # ── BLUEPRINT MODE TOGGLE ────────────────────────────────────────────────────────
    st.markdown("<div class='metric-label' style='margin-bottom:10px; color:#a78bfa;'>📐 CROSS-SECTION BLUEPRINT</div>", unsafe_allow_html=True)
    bp_mode = st.radio("Blueprint Mode", ["⚠️ CURRENT STATE", "✅ OPTIMIZED 2030"], horizontal=True, label_visibility="collapsed")

    show_redesigned = "OPTIMIZED" in bp_mode
    svg_after = after if show_redesigned else None

    svg_html = generate_blueprint_svg(row.to_dict(), svg_after)
    components.html(
        f'<div style="background:#030712; padding:16px; border-radius:12px; border:1px solid rgba(124,58,237,0.2); box-shadow:0 8px 32px rgba(0,0,0,0.4);">{svg_html}</div>',
        height=520, scrolling=False
    )

    # Quick comparison toggle
    st.markdown("<div class='metric-label' style='margin-top:20px; margin-bottom:12px; color:#00d4ff;'>📊 BEFORE vs AFTER METRICS</div>", unsafe_allow_html=True)
    c1,c2,c3,c4 = st.columns(4)
    c1.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(255,59,92,0.2); padding:20px; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.2);"><div class="metric-label" style="color:#94a3b8;">CRITICALITY</div><div style="display:flex; align-items:baseline; gap:10px; margin-top:8px;"><span class="mono" style="color:#ff3b5c; font-size:2rem; font-weight:800;">{row["danger_score"]}</span><span style="color:#64748b; font-size:1rem;">→</span><span class="mono" style="color:#00ff88; font-size:2rem; font-weight:800; text-shadow:0 0 10px rgba(0,255,136,0.3);">{after["redesigned_danger"]}</span></div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,212,255,0.2); padding:20px; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.2);"><div class="metric-label" style="color:#94a3b8;">ACCESSIBILITY</div><div style="display:flex; align-items:baseline; gap:10px; margin-top:8px;"><span class="mono" style="color:#64748b; font-size:2rem; font-weight:800;">{row["accessibility_score"]}</span><span style="color:#64748b; font-size:1rem;">→</span><span class="mono" style="color:#00d4ff; font-size:2rem; font-weight:800; text-shadow:0 0 10px rgba(0,212,255,0.3);">{after["redesigned_accessibility"]}</span></div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,255,136,0.2); padding:20px; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.2);"><div class="metric-label" style="color:#94a3b8;">SUSTAINABILITY</div><div style="display:flex; align-items:baseline; gap:10px; margin-top:8px;"><span class="mono" style="color:#64748b; font-size:2rem; font-weight:800;">{row["sustainability_score"]}</span><span style="color:#64748b; font-size:1rem;">→</span><span class="mono" style="color:#00ff88; font-size:2rem; font-weight:800; text-shadow:0 0 10px rgba(0,255,136,0.3);">{after["redesigned_sustainability"]}</span></div></div>', unsafe_allow_html=True)
    c4.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(245,158,11,0.2); padding:20px; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.2);"><div class="metric-label" style="color:#94a3b8;">CARBON/DAY</div><div style="display:flex; align-items:baseline; gap:10px; margin-top:8px;"><span class="mono" style="color:#f59e0b; font-size:2rem; font-weight:800;">{row["carbon_baseline"]}</span><span style="color:#64748b; font-size:1rem;">→</span><span class="mono" style="color:#00ff88; font-size:2rem; font-weight:800; text-shadow:0 0 10px rgba(0,255,136,0.3);">{after["redesigned_carbon"]}</span></div></div>', unsafe_allow_html=True)

    st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:40px 0;'>", unsafe_allow_html=True)

    # ── DIAGNOSTIC AND FLOW DIAGRAM ──────────────────────────────────────────────
    d1, d2 = st.columns([4, 6])
    with d1:
        st.markdown("<div class='metric-label' style='margin-bottom:16px; color:#ff3b5c;'>🚨 IDENTIFIED ROOT CAUSES</div>", unsafe_allow_html=True)
        reasons = danger_narrative(row.to_dict())
        for i, reason in enumerate(reasons):
            col_r = "#ff3b5c" if i == 0 else "#f59e0b" if i == 1 else "#00d4ff"
            st.markdown(f"""
            <div style='display:flex; align-items:flex-start; gap:16px; background:rgba(3,7,18,0.5);
                        border:1px solid rgba(255,255,255,0.05); border-left:4px solid {col_r}; padding:16px; margin-bottom:12px; border-radius:8px; box-shadow:0 4px 15px rgba(0,0,0,0.2);'>
                <div style='color:{col_r}; font-size:1.5rem; font-weight:900; font-family:"Space Grotesk",sans-serif; line-height:1;'>0{i+1}</div>
                <div style='color:#cbd5e1; font-size:0.95rem; line-height:1.5;'>{reason}</div>
            </div>
            """, unsafe_allow_html=True)
            
    with d2:
        st.markdown("<div class='metric-label' style='margin-bottom:16px; color:#a78bfa;'>🔀 INTERSECTION AUDIT FLOWCHART</div>", unsafe_allow_html=True)
        # FIX 4: use parameterised audit mermaid per intersection
        mermaid_code = generate_audit_mermaid(row.to_dict())
        mermaid_html = f"""
        <div style="background:rgba(3,7,18,0.7); padding:20px; border-radius:12px; border:1px solid rgba(124,58,237,0.2); box-shadow:0 8px 32px rgba(0,0,0,0.3);">
        <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
        <script>mermaid.initialize({{startOnLoad:true, theme:'dark', themeVariables:{{primaryColor:'#1e293b', primaryTextColor:'#f0f9ff', primaryBorderColor:'#a78bfa', lineColor:'#00d4ff', secondaryColor:'#0f172a', tertiaryColor:'#030712'}}}});</script>
        <div class="mermaid" style="text-align:center;">
        {mermaid_code}
        </div>
        </div>"""
        components.html(mermaid_html, height=450, scrolling=True)


    st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:40px 0;'>", unsafe_allow_html=True)

    # ── SDG AND IMPACT PANEL ───────────────────────────────────────────────────
    st.markdown("<div class='metric-label' style='margin-bottom:16px; color:#00ff88; text-align:center; font-size:1rem;'>🌍 UN SUSTAINABLE DEVELOPMENT GOAL ALIGNMENT</div>", unsafe_allow_html=True)
    sdg_html = get_sdg_html(gains)
    st.markdown(sdg_html, unsafe_allow_html=True)

    st.markdown("<div class='metric-label' style='margin-top:40px; margin-bottom:20px; color:#00d4ff; text-align:center; font-size:1rem;'>📈 PROJECTED 10-YEAR CITY-WIDE IMPACT</div>", unsafe_allow_html=True)
    total_nodes = len(df[df["danger_score"] >= 4.5])
    scale_factor = total_nodes
    s1,s2,s3,s4 = st.columns(4)
    s1.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,212,255,0.2); padding:24px; border-radius:16px; text-align:center; box-shadow:0 8px 32px rgba(0,0,0,0.2);"><div class="metric-label" style="color:#94a3b8; font-size:0.75rem;">NODES TO UPGRADE</div><div class="metric-value mono" style="color:#00d4ff; font-size:3rem; font-weight:900; text-shadow:0 0 15px rgba(0,212,255,0.3);">{total_nodes}</div></div>', unsafe_allow_html=True)
    s2.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(0,255,136,0.2); padding:24px; border-radius:16px; text-align:center; box-shadow:0 8px 32px rgba(0,0,0,0.2);"><div class="metric-label" style="color:#94a3b8; font-size:0.75rem;">TOTAL CO₂ SAVED (t)</div><div class="metric-value mono" style="color:#00ff88; font-size:3rem; font-weight:900; text-shadow:0 0 15px rgba(0,255,136,0.3);">{gains["carbon_saved_per_year_tonnes"]*scale_factor:.0f}</div></div>', unsafe_allow_html=True)
    s3.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(167,139,250,0.2); padding:24px; border-radius:16px; text-align:center; box-shadow:0 8px 32px rgba(0,0,0,0.2);"><div class="metric-label" style="color:#94a3b8; font-size:0.75rem;">TREES PLANTED</div><div class="metric-value mono" style="color:#a78bfa; font-size:3rem; font-weight:900; text-shadow:0 0 15px rgba(167,139,250,0.3);">+{gains["trees_added"]*scale_factor}</div></div>', unsafe_allow_html=True)
    s4.markdown(f'<div style="background:rgba(3,7,18,0.6); border:1px solid rgba(245,158,11,0.2); padding:24px; border-radius:16px; text-align:center; box-shadow:0 8px 32px rgba(0,0,0,0.2);"><div class="metric-label" style="color:#94a3b8; font-size:0.75rem;">LIVES SAVED/YR</div><div class="metric-value mono" style="color:#f59e0b; font-size:3rem; font-weight:900; text-shadow:0 0 15px rgba(245,158,11,0.3);">{gains["annual_accidents_saved"]*scale_factor:.0f}</div></div>', unsafe_allow_html=True)

    st.markdown("<br><br>", unsafe_allow_html=True)
    
    # Download blueprint as text
    blueprint_report = f"""PedSafe AI — INTERSECTION BLUEPRINT REPORT
{'='*50}
INTERSECTION: {row['name']}
ZONE: {row['zone']}
COORDINATES: {row['lat']}, {row['lon']}

CURRENT STATE:
  Danger Score: {row['danger_score']}/10
  Accessibility: {row['accessibility_score']}/100
  Sustainability: {row['sustainability_score']}/100
  Carbon Baseline: {row['carbon_baseline']} kg/day

AI REDESIGN RECOMMENDATIONS:
  New Danger Score: {after['redesigned_danger']}/10 (↓{after['danger_reduction']})
  New Accessibility: {after['redesigned_accessibility']}/100 (↑{after['accessibility_gain']})
  New Sustainability: {after['redesigned_sustainability']}/100 (↑{after['sustainability_gain']})

SUSTAINABILITY GAINS:
  CO₂ Saved: {gains['carbon_saved_per_year_tonnes']}t/year
  Trees Added: +{gains['trees_added']}
  Accidents Prevented: {gains['annual_accidents_saved']}/year
  Economic Saving: ₹{gains['economic_saving_lakh_inr']}L

INFRASTRUCTURE UPGRADES REQUIRED:
  Footpath: {'✓ EXISTS' if row['has_footpath'] else '✗ ADD 2.5m wide footpath with tactile paving'}
  Crossing: {'✓ EXISTS' if row['has_crossing'] else '✗ ADD LED zebra crossing'}
  Signals: {'✓ EXISTS' if row['has_signals'] else '✗ ADD smart pedestrian signals with countdown'}
  Lighting: {'✓ EXISTS' if row['has_lighting'] else '✗ ADD solar-powered LED street lighting'}
  Ramp: {'✓ EXISTS' if row['has_ramp'] else '✗ ADD universal accessibility ramps'}
  Cycling Lane: ✗ ADD 2m protected cycling lane
  Green Cover: ADD {max(0, 20 - int(row['green_cover_pct']))}% more green coverage

SDG ALIGNMENT:
  SDG 3 — Good Health & Well-Being
  SDG 11 — Sustainable Cities & Communities
  SDG 13 — Climate Action
  SDG 10 — Reduced Inequalities

Generated by PedSafe AI | Hackathon Edition
"""
    st.download_button("📥 DOWNLOAD BLUEPRINT REPORT", blueprint_report,
                       file_name=f"pedsafe_blueprint_{row['name'].replace(' ','_')}.txt",
                       mime="text/plain")


# ════════════════════════════════════════════════════════════════════════════════
# MODULE 6 — 2030 FUTURE VISION (WOW FEATURE)
# ════════════════════════════════════════════════════════════════════════════════
elif "Future Vision" in page:
    st.markdown("<h3><span style='color:#00ff88'>2030 SUSTAINABLE BENGALURU</span> VISION</h3>", unsafe_allow_html=True)
    st.markdown("<p style='color:#94a3b8;'>Simulating city-wide execution of PedSafe AI redesign protocols across all nodes.</p>", unsafe_allow_html=True)

    vision_enabled = st.toggle("ACTIVATE 2030 VISION", False)

    if vision_enabled:
        # Calculate city wide gains
        total_carbon = 0
        total_trees = 0
        total_accidents = 0
        for _, r in df.iterrows():
            if r['danger_score'] >= 4.5:
                res = apply_redesign(r)
                gain = compute_sustainability_gains(r.to_dict(), res)
                total_carbon += gain['carbon_saved_per_year_tonnes']
                total_trees += gain['trees_added']
                total_accidents += gain['annual_accidents_saved']

        st.markdown(f"""
        <div style="display:flex; justify-content:space-between; background:rgba(0,255,136,0.1); border:1px solid #00ff88; border-radius:12px; padding:20px; margin-bottom:20px; box-shadow:0 0 30px rgba(0,255,136,0.15);">
            <div style="text-align:center; width:33%;">
                <div class="metric-label" style="color:#00ff88;">CITY CO₂ REDUCTION / YR</div>
                <div class="mono" style="font-size:2.5rem; color:#00ff88; font-weight:700; text-shadow:0 0 10px #00ff88;">{total_carbon:.0f}t</div>
            </div>
            <div style="text-align:center; width:33%; border-left:1px solid rgba(0,255,136,0.2); border-right:1px solid rgba(0,255,136,0.2);">
                <div class="metric-label" style="color:#00ff88;">NEW URBAN CANOPY</div>
                <div class="mono" style="font-size:2.5rem; color:#00ff88; font-weight:700; text-shadow:0 0 10px #00ff88;">+{total_trees}</div>
            </div>
            <div style="text-align:center; width:33%;">
                <div class="metric-label" style="color:#00ff88;">ACCIDENTS PREVENTED</div>
                <div class="mono" style="font-size:2.5rem; color:#00ff88; font-weight:700; text-shadow:0 0 10px #00ff88;">{total_accidents:.1f}/yr</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.info("Toggle vision to simulate full city-wide deployment of AI recommendations.")

    st.markdown("<div class='metric-label' style='margin-bottom:10px;'>MACRO MAP VIEW</div>", unsafe_allow_html=True)
    m = build_main_map(df, filter_risk="ALL", show_heatmap=True, future_vision=vision_enabled)
    st_folium(m, width=None, height=600, returned_objects=[])


# ════════════════════════════════════════════════════════════════════════════════
# MODULE 5 — ANALYTICS HUB
# ════════════════════════════════════════════════════════════════════════════════
elif "Analytics" in page:
    st.markdown("<h3>DATA LAKE & ANALYTICS HUB</h3>", unsafe_allow_html=True)
    
    col1,col2 = st.columns(2)
    
    with col1:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("<div class='metric-label' style='margin-bottom:15px;'>CRITICALITY DISTRIBUTION</div>", unsafe_allow_html=True)
        fig = px.histogram(df, x="danger_score", nbins=20, color_discrete_sequence=["#00d4ff"], template="plotly_dark")
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=300, font=dict(family="Space Grotesk"), margin=dict(l=0,r=0,t=0,b=0))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
    with col2:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("<div class='metric-label' style='margin-bottom:15px;'>AI FEATURE IMPORTANCE (GLOBAL)</div>", unsafe_allow_html=True)
        top_f = model.get_top_features(7)
        fi_df = pd.DataFrame(top_f)
        fig = px.bar(fi_df, x="importance", y="feature", orientation="h", color="importance", color_continuous_scale=["#00d4ff","#00ff88"], template="plotly_dark")
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=300, font=dict(family="Space Grotesk"), margin=dict(l=0,r=0,t=0,b=0), yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════════════
# MODULE 10 — BUDGET PRIORITISER  (FEATURE 5)
# ════════════════════════════════════════════════════════════════════════════════
elif "Budget Prioritiser" in page:
    st.markdown("""
<div style="background: linear-gradient(135deg, rgba(0,255,136,0.06) 0%, rgba(245,158,11,0.06) 100%);
        border: 1px solid rgba(0,255,136,0.2); border-radius: 16px; padding: 32px; margin-bottom: 32px;
        box-shadow: 0 12px 40px rgba(0,0,0,0.3); backdrop-filter: blur(12px);">
  <h1 style="margin: 0 0 12px 0; font-family: 'Space Grotesk', sans-serif; font-size: 2.5rem; font-weight: 900;">
    <span style="color: #fff;">BBMP Budget</span><br>
    <span style="background: linear-gradient(90deg, #00ff88, #f59e0b); -webkit-background-clip: text; -webkit-text-fill-color: transparent;"> Prioritiser</span>
  </h1>
  <div style="color: #cbd5e1; font-size: 1rem; line-height: 1.6;">
    Given a fixed BBMP budget, which intersections should be fixed first for maximum social impact?
    Uses MoRTH 2022 injury rates and NITI Aayog DALY methodology.
  </div>
</div>
""", unsafe_allow_html=True)

    total_budget_cr = st.slider(
        "Total BBMP Budget (₹ Crore)", 10, 200, 50, step=5,
        help="Adjust to see which intersections fit within budget for maximum ROI"
    )
    total_budget_inr = total_budget_cr * 10_000_000

    df_prio = st.session_state.df.copy()

    # Estimate cost and ROI for each intersection
    _prio_rows = []
    for _, prow in df_prio.iterrows():
        estimated_cost = 12_000_000 * 0.8  # ₹1.2Cr/km × 0.8km average
        roi = calculate_social_roi(
            before_danger=float(prow['danger_score']),
            after_danger=float(prow['danger_score']) * 0.28,
            street_length_km=0.8,
            total_cost_inr=estimated_cost,
        )
        _prio_rows.append({
            'location':          prow['name'],
            'danger_score':      float(prow['danger_score']),
            'estimated_cost_cr': round(estimated_cost / 10_000_000, 2),
            'injuries_prevented':roi['injuries_prevented_per_year'],
            'roi_ratio':         roi['roi_ratio'],
            'roi_per_crore':     roi['injuries_prevented_per_year'] / (estimated_cost / 10_000_000),
        })

    priority_df = pd.DataFrame(_prio_rows).sort_values('roi_per_crore', ascending=False).reset_index(drop=True)

    # Greedy selection: pick highest ROI intersections until budget exhausted
    selected = []
    budget_remaining = total_budget_cr
    cumulative_injuries = 0.0
    for _, prow in priority_df.iterrows():
        if prow['estimated_cost_cr'] <= budget_remaining:
            selected.append(prow['location'])
            budget_remaining -= prow['estimated_cost_cr']
            cumulative_injuries += prow['injuries_prevented']

    st.success(
        f"**Optimal plan:** Fix **{len(selected)} intersections** · "
        f"Save **~{cumulative_injuries:.0f} injuries/year** · "
        f"Budget remaining: ₹{budget_remaining:.1f}Cr"
    )

    priority_df['selected'] = priority_df['location'].isin(selected)
    priority_df['color']    = priority_df['selected'].map({True: '#55cc77', False: '#cc5555'})

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=priority_df['location'],
        y=priority_df['injuries_prevented'],
        marker_color=priority_df['color'].tolist(),
        text=priority_df['location'].apply(lambda l: '✓ Selected' if l in selected else ''),
        textposition='outside',
        name='Injuries prevented/year',
    ))
    fig.update_layout(
        title=f'Intersection Priority Ranking (Budget: ₹{total_budget_cr}Cr) — Green = selected',
        xaxis_tickangle=-45,
        plot_bgcolor='#0a1410',
        paper_bgcolor='#0a1410',
        font_color='#aaa',
        font_family='Space Grotesk',
        height=420,
        showlegend=False,
        margin=dict(t=50, b=120),
    )
    st.plotly_chart(fig, use_container_width=True)

    # Styled data table
    display_df = priority_df[['location','danger_score','estimated_cost_cr','injuries_prevented','roi_ratio','selected']].rename(columns={
        'location':           'Intersection',
        'danger_score':       'Danger /10',
        'estimated_cost_cr':  'Cost (₹Cr)',
        'injuries_prevented': 'Injuries Prevented/yr',
        'roi_ratio':          'ROI (×)',
        'selected':           'In Budget?',
    })
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    # CSV export
    csv_data = priority_df.to_csv(index=False).encode()
    st.download_button(
        "⬇ Download Priority Report (CSV)",
        csv_data,
        "PedSafe_Budget_Priority.csv",
        "text/csv",
    )
    st.caption("_Methodology: NITI Aayog HTA 2021 · MoRTH 2022 · WHO Road Safety · Greedy ROI optimisation_")


