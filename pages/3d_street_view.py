"""
PedSafe AI — 3D Street Visualization Module
Interactive 3D street scene with before/after transformation animation.
"""

import streamlit as st
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from utils.street_3d_visualizer import Street3DVisualizer
from utils.data_generator import generate_intersection_data
import plotly.graph_objects as go

st.set_page_config(
    page_title="3D Street Visualizer | PedSafe AI",
    page_icon="🏙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS matching the main app
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700&family=Inter:wght@300;400;600&display=swap');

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

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    background: var(--bg-color);
    color: var(--text-main);
}

.stApp {
    background: radial-gradient(circle at 50% -20%, #0f172a 0%, #030712 100%);
}

h1, h2, h3 {
    font-family: 'Space Grotesk', sans-serif;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: var(--text-main);
}

.metric-label {
    font-size: 0.75rem;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 2px;
    font-weight: 600;
}

.glass-card {
    background: var(--glass-bg);
    backdrop-filter: blur(12px);
    border: 1px solid var(--glass-border);
    border-radius: 16px;
    padding: 24px;
    box-shadow: 0 8px 32px rgba(0,0,0,0.4);
}

.stButton button {
    width: 100%;
    background: linear-gradient(90deg, #0f172a, #1e293b);
    border: 1px solid var(--electric-blue);
    color: var(--text-main);
    font-family: 'Space Grotesk', sans-serif;
    text-transform: uppercase;
    letter-spacing: 1px;
    transition: all 0.3s ease;
    box-shadow: 0 0 15px rgba(0,212,255,0.1);
}

.stButton button:hover {
    border-color: var(--neon-green);
    box-shadow: 0 0 20px rgba(0,255,136,0.3);
    color: var(--neon-green);
}
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'df_3d' not in st.session_state:
    st.session_state.df_3d = generate_intersection_data()
if 'show_optimized' not in st.session_state:
    st.session_state.show_optimized = False
if 'selected_street_3d' not in st.session_state:
    st.session_state.selected_street_3d = None

df = st.session_state.df_3d

# Header
st.markdown("""
<div style="background: linear-gradient(135deg, rgba(0,212,255,0.06) 0%, rgba(124,58,237,0.06) 100%);
            border: 1px solid rgba(0,212,255,0.2); border-radius: 16px; padding: 32px; margin-bottom: 32px;
            box-shadow: 0 12px 40px rgba(0,0,0,0.3); backdrop-filter: blur(12px);">
  <div style="display:flex; align-items: center; gap: 12px; margin-bottom: 12px;">
    <span style="background: rgba(0,212,255,0.15); border: 1px solid rgba(0,212,255,0.4); color: #00d4ff; 
                 padding: 6px 14px; border-radius: 30px; font-size: 0.65rem; font-weight: 800; letter-spacing: 2px; text-transform: uppercase;">
      <span style="display:inline-block; width:6px; height:6px; background:#00ff88; border-radius:50%; margin-right:6px; box-shadow:0 0 8px #00ff88; animation: pulse 2s infinite;"></span>
      3D Engine Active
    </span>
    <span style="color: #64748b; font-size: 0.8rem; letter-spacing: 2px; text-transform: uppercase; font-weight: 700;">Street Transformation Simulator</span>
  </div>
  <h1 style="margin: 0 0 12px 0; font-family: 'Space Grotesk', sans-serif; font-size: 2.5rem; font-weight: 900; letter-spacing: -1px;">
    <span style="color: #fff;">3D Street Scene<br></span>
    <span style="background: linear-gradient(90deg, #00d4ff, #a78bfa); -webkit-background-clip: text; -webkit-text-fill-color: transparent;"> Visualizer</span>
  </h1>
  <div style="color: #cbd5e1; font-size: 1rem; line-height: 1.6;">
    High-detail 3D street visualization with GSAP-style transformation from existing dangerous conditions to IRC:103 optimized layouts.
  </div>
</div>
""", unsafe_allow_html=True)

# Sidebar controls
with st.sidebar:
    st.markdown("<h2 style='color:#00d4ff'>🎮 CONTROLS</h2>", unsafe_allow_html=True)
    
    # Street selection
    street_names = df['name'].tolist()
    selected_street = st.selectbox(
        "Select Street",
        street_names,
        key='street_selector_3d'
    )
    
    st.divider()
    
    # View mode
    st.markdown("<div class='metric-label' style='margin-bottom:10px;'>VIEW MODE</div>", unsafe_allow_html=True)
    view_mode = st.radio(
        "View",
        ["⚠️ Existing Conditions", "✨ Optimized Design", "🔄 Side-by-Side Comparison"],
        label_visibility="collapsed"
    )
    
    st.divider()
    
    # Display options
    st.markdown("<div class='metric-label' style='margin-bottom:10px;'>DISPLAY OPTIONS</div>", unsafe_allow_html=True)
    show_stats = st.checkbox("Show Statistics Bar", value=True)
    show_legend = st.checkbox("Show Element Legend", value=True)
    
    st.divider()
    
    # Info
    st.markdown("""
    <div style='background:rgba(0,212,255,0.08); border:1px solid rgba(0,212,255,0.2); 
                border-radius:8px; padding:12px; font-size:0.85rem;'>
        <b style='color:#00d4ff;'>💡 TIP</b><br>
        <span style='color:#94a3b8;'>
        Use your mouse to rotate, zoom, and pan the 3D scene. 
        Compare before/after to see the dramatic transformation!
        </span>
    </div>
    """, unsafe_allow_html=True)

# Get selected street data
row = df[df['name'] == selected_street].iloc[0]

# Initialize visualizer
visualizer = Street3DVisualizer()

# Main content area
if "Side-by-Side" in view_mode:
    st.markdown("<div class='metric-label' style='margin-bottom:16px; color:#00d4ff;'>🔄 BEFORE & AFTER COMPARISON</div>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("<div style='text-align:center; color:#ff3b5c; font-weight:700; margin-bottom:8px;'>⚠️ EXISTING CONDITIONS</div>", unsafe_allow_html=True)
        before_fig = visualizer.create_complete_scene(row, redesigned=False)
        st.plotly_chart(before_fig, use_container_width=True)
        
        if show_stats:
            before_stats = visualizer.get_stats_data(row, redesigned=False)
            st.markdown(f"""
            <div style='background:rgba(255,59,92,0.08); border:1px solid rgba(255,59,92,0.3); 
                        border-radius:12px; padding:16px; margin-top:16px;'>
                <div style='display:grid; grid-template-columns: 1fr 1fr; gap:12px; font-size:0.85rem;'>
                    <div><span style='color:#94a3b8;'>Safety:</span> <b style='color:#ff3b5c;'>{before_stats['danger_score']}/100</b></div>
                    <div><span style='color:#94a3b8;'>Access:</span> <b style='color:#00d4ff;'>{before_stats['accessibility']}/100</b></div>
                    <div><span style='color:#94a3b8;'>Eco:</span> <b style='color:#00ff88;'>{before_stats['sustainability']}/100</b></div>
                    <div><span style='color:#94a3b8;'>Walk:</span> <b style='color:#a78bfa;'>{before_stats['walkability']}/100</b></div>
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("<div style='text-align:center; color:#00ff88; font-weight:700; margin-bottom:8px;'>✨ IRC:103 OPTIMIZED</div>", unsafe_allow_html=True)
        after_fig = visualizer.create_complete_scene(row, redesigned=True)
        st.plotly_chart(after_fig, use_container_width=True)
        
        if show_stats:
            after_stats = visualizer.get_stats_data(row, redesigned=True)
            st.markdown(f"""
            <div style='background:rgba(0,255,136,0.08); border:1px solid rgba(0,255,136,0.3); 
                        border-radius:12px; padding:16px; margin-top:16px;'>
                <div style='display:grid; grid-template-columns: 1fr 1fr; gap:12px; font-size:0.85rem;'>
                    <div><span style='color:#94a3b8;'>Safety:</span> <b style='color:#00ff88;'>{after_stats['danger_score']}/100</b></div>
                    <div><span style='color:#94a3b8;'>Access:</span> <b style='color:#00d4ff;'>{after_stats['accessibility']}/100</b></div>
                    <div><span style='color:#94a3b8;'>Eco:</span> <b style='color:#00ff88;'>{after_stats['sustainability']}/100</b></div>
                    <div><span style='color:#94a3b8;'>Walk:</span> <b style='color:#a78bfa;'>{after_stats['walkability']}/100</b></div>
                    <div style='grid-column: 1 / -1;'><span style='color:#94a3b8;'>Est. Cost:</span> <b style='color:#f59e0b;'>{after_stats['cost']}</b></div>
                </div>
            </div>
            """, unsafe_allow_html=True)

else:
    # Single view mode
    redesigned = "Optimized" in view_mode
    
    st.markdown(f"<div class='metric-label' style='margin-bottom:16px; color:#00d4ff;'>{'✨ OPTIMIZED DESIGN' if redesigned else '⚠️ EXISTING CONDITIONS'}</div>", unsafe_allow_html=True)
    
    fig = visualizer.create_complete_scene(row, redesigned=redesigned)
    st.plotly_chart(fig, use_container_width=True, key='main_3d_view')
    
    # Statistics bar
    if show_stats:
        stats = visualizer.get_stats_data(row, redesigned=redesigned)
        
        color_scheme = 'rgba(0,255,136,0.08)' if redesigned else 'rgba(255,59,92,0.08)'
        border_color = 'rgba(0,255,136,0.3)' if redesigned else 'rgba(255,59,92,0.3)'
        
        st.markdown(f"""
        <div style='background:{color_scheme}; border:1px solid {border_color}; 
                    border-radius:12px; padding:20px; margin-top:24px;'>
            <div style='display:grid; grid-template-columns: repeat(5, 1fr); gap:20px; text-align:center;'>
                <div>
                    <div class='metric-label' style='margin-bottom:8px;'>SAFETY SCORE</div>
                    <div style='font-size:2rem; font-weight:800; color:{"#00ff88" if redesigned else "#ff3b5c"}; font-family:"Space Grotesk",sans-serif;'>{stats['danger_score']}<span style='font-size:1rem; color:#64748b;'>/100</span></div>
                </div>
                <div>
                    <div class='metric-label' style='margin-bottom:8px;'>ACCESSIBILITY</div>
                    <div style='font-size:2rem; font-weight:800; color:#00d4ff; font-family:"Space Grotesk",sans-serif;'>{stats['accessibility']}<span style='font-size:1rem; color:#64748b;'>/100</span></div>
                </div>
                <div>
                    <div class='metric-label' style='margin-bottom:8px;'>SUSTAINABILITY</div>
                    <div style='font-size:2rem; font-weight:800; color:#00ff88; font-family:"Space Grotesk",sans-serif;'>{stats['sustainability']}<span style='font-size:1rem; color:#64748b;'>/100</span></div>
                </div>
                <div>
                    <div class='metric-label' style='margin-bottom:8px;'>AI STATUS</div>
                    <div style='font-size:1.2rem; font-weight:800; color:{"#00ff88" if redesigned else "#94a3b8"}; font-family:"Space Grotesk",sans-serif;'>{stats['status']}</div>
                </div>
                <div>
                    <div class='metric-label' style='margin-bottom:8px;'>EST. COST/KM</div>
                    <div style='font-size:1.2rem; font-weight:800; color:#f59e0b; font-family:"Space Grotesk",sans-serif;'>{stats['cost']}</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

# Legend
if show_legend:
    st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:30px 0;'>", unsafe_allow_html=True)
    st.markdown("<div class='metric-label' style='margin-bottom:16px;'>🎨 ELEMENT LEGEND</div>", unsafe_allow_html=True)
    
    legend_items = [
        ('#1c1c24', 'Carriageway'),
        ('#c8b89a', 'Footpath'),
        ('#16a34a', 'MUZ / Green Zone'),
        ('#1e40af', 'Cycle Track'),
        ('#facc15', 'Center Line'),
        ('#f8fafc', 'Crosswalk'),
        ('#15803d', 'Trees'),
        ('#fef9c3', 'Street Lighting'),
    ]
    
    cols = st.columns(4)
    for idx, (color, label) in enumerate(legend_items):
        with cols[idx % 4]:
            st.markdown(f"""
            <div style='display:flex; align-items:center; gap:8px; margin-bottom:8px;'>
                <div style='width:16px; height:16px; background:{color}; border-radius:4px; border:1px solid rgba(255,255,255,0.2);'></div>
                <span style='font-size:0.85rem; color:#cbd5e1;'>{label}</span>
            </div>
            """, unsafe_allow_html=True)

# Additional info section
st.markdown("<hr style='border-color:rgba(255,255,255,0.05); margin:30px 0;'>", unsafe_allow_html=True)

col_info1, col_info2, col_info3 = st.columns(3)

with col_info1:
    st.markdown("""
    <div class='glass-card'>
        <h3 style='color:#00d4ff; margin-top:0;'>🎯 IRC:103 Compliance</h3>
        <p style='color:#94a3b8; font-size:0.9rem; line-height:1.6;'>
        The optimized design follows IRC:103 (Pedestrian Facilities) and NACTO Urban Street Design Guide standards, 
        ensuring minimum 2.5m footpaths, protected cycling lanes, and universal accessibility features.
        </p>
    </div>
    """, unsafe_allow_html=True)

with col_info2:
    st.markdown("""
    <div class='glass-card'>
        <h3 style='color:#00ff88; margin-top:0;'>🌱 Sustainability Impact</h3>
        <p style='color:#94a3b8; font-size:0.9rem; line-height:1.6;'>
        Green corridors with native trees reduce urban heat island effect by 3-5°C, 
        absorb CO₂, and improve air quality. Multi-utility zones provide space for utilities 
        without disrupting pedestrian flow.
        </p>
    </div>
    """, unsafe_allow_html=True)

with col_info3:
    st.markdown("""
    <div class='glass-card'>
        <h3 style='color:#a78bfa; margin-top:0;'>♿ Universal Access</h3>
        <p style='color:#94a3b8; font-size:0.9rem; line-height:1.6;'>
        Tactile paving for visually impaired, 1:12 ramps for wheelchairs, 
        continuous footpaths without obstructions, and auditory signals at crossings 
        ensure the street is accessible to all citizens.
        </p>
    </div>
    """, unsafe_allow_html=True)

# Footer
st.markdown("""
<div style='text-align:center; margin-top:40px; padding:20px; color:#64748b; font-size:0.85rem;'>
    <b style='color:#00d4ff;'>PedSafe AI</b> · 3D Street Visualizer · 
    Built with Plotly & Python · Inspired by sustainable urban design principles
</div>
""", unsafe_allow_html=True)
