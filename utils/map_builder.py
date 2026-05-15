"""
PedSafe AI — Map Builder (Folium)
Generates interactive Folium maps used by the Streamlit dashboard.
"""

import folium
from folium.plugins import MarkerCluster, HeatMap
import pandas as pd
import json

# ── Colour helpers ──────────────────────────────────────────────────────────────
def _risk_color(score: float) -> str:
    if score >= 7.0:
        return "#ff3b5c" # Neon Red
    elif score >= 4.5:
        return "#ffb800" # Amber
    return "#00ff88" # Neon Green

def _risk_emoji(score: float) -> str:
    if score >= 7.0:
        return "🔴"
    elif score >= 4.5:
        return "🟡"
    return "🟢"

def _popup_html(row: pd.Series, redesigned: bool = False) -> str:
    """Build rich HTML popup for a map marker with glassmorphism styling."""
    danger  = row.get("redesigned_danger",       row["danger_score"])   if redesigned else row["danger_score"]
    access  = row.get("redesigned_accessibility",row["accessibility_score"]) if redesigned else row["accessibility_score"]
    sustain = row.get("redesigned_sustainability",row["sustainability_score"]) if redesigned else row["sustainability_score"]
    walk    = row.get("redesigned_walkability",  row["walkability_index"])    if redesigned else row["walkability_index"]
    tag     = "⚡ SUSTAINABLE 2030 DESIGN" if redesigned else ""

    bar_danger  = int((10 - danger) / 10 * 100)
    bar_access  = int(access)
    bar_sustain = int(sustain)
    bar_walk    = int(walk)

    def bar(pct, color):
        return (
            f'<div style="background:rgba(255,255,255,0.1);border-radius:4px;height:6px;margin:4px 0">'
            f'<div style="width:{pct}%;background:{color};height:6px;border-radius:4px;box-shadow:0 0 10px {color}"></div>'
            f'</div>'
        )

    html = f"""
    <div style="font-family:'Space Grotesk',Inter,sans-serif;width:280px;color:#f0f9ff;background:rgba(15,23,42,0.85);
                border-radius:12px;padding:16px;border:1px solid rgba(0,212,255,0.3);backdrop-filter:blur(10px);
                box-shadow: 0 8px 32px rgba(0,0,0,0.5);">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px; border-bottom:1px solid rgba(255,255,255,0.1); padding-bottom:8px;">
        <b style="font-size:14px;color:#00d4ff;text-transform:uppercase;letter-spacing:1px;">{row['name']}</b>
        <span style="font-size:10px;color:#030712;background:#00d4ff;font-weight:bold;
                     padding:2px 6px;border-radius:4px">{row['zone']}</span>
      </div>
      {f'<div style="color:#00ff88;font-size:11px;font-weight:800;margin-bottom:12px;text-shadow:0 0 5px #00ff88;">{tag}</div>' if redesigned else ''}
      
      <div style="font-size:11px;color:#94a3b8;margin-bottom:4px;font-family:'JetBrains Mono',monospace;">
        CRITICALITY: <b style="color:#ff3b5c">{danger}/10</b>
      </div>
      {bar(bar_danger, '#ff3b5c' if danger>=7 else '#ffb800' if danger>=4.5 else '#00ff88')}

      <div style="font-size:11px;color:#94a3b8;margin-bottom:4px;font-family:'JetBrains Mono',monospace;">
        ACCESS: <b style="color:#00d4ff">{access}/100</b>
      </div>
      {bar(bar_access, '#00d4ff')}

      <div style="font-size:11px;color:#94a3b8;margin-bottom:4px;font-family:'JetBrains Mono',monospace;">
        ECO-SCORE: <b style="color:#00ff88">{sustain}/100</b>
      </div>
      {bar(bar_sustain, '#00ff88')}

      <div style="font-size:11px;color:#94a3b8;margin-bottom:4px;font-family:'JetBrains Mono',monospace;">
        WALKABILITY: <b style="color:#7c3aed">{walk}/100</b>
      </div>
      {bar(bar_walk, '#7c3aed')}

      <div style="margin-top:12px;font-size:10px;color:#64748b;display:flex;justify-content:space-between;background:rgba(0,0,0,0.3);padding:6px;border-radius:6px;">
        <span>SPD: <b style="color:#f0f9ff">{row['vehicle_speed']}</b></span>
        <span>WDT: <b style="color:#f0f9ff">{row['road_width']}m</b></span>
        <span>ECO: <b style="color:#00ff88">{row['green_cover_pct']}%</b></span>
      </div>
    </div>
    """
    return html


def build_main_map(
    df: pd.DataFrame,
    filter_risk: str = "ALL",
    show_heatmap: bool = False,
    center: list = None,
    future_vision: bool = False
) -> folium.Map:
    """
    Build the primary interactive cyber-urban risk map.
    filter_risk: 'ALL' | 'HIGH RISK' | 'MEDIUM RISK' | 'LOW RISK'
    future_vision: If True, renders all points as green (simulated 2030 future).
    """
    if center is None:
        center = [12.9716, 77.5946]

    m = folium.Map(
        location=center,
        zoom_start=12,
        tiles=None,
    )

    # ── Dark Cyber-Urban Tile Layer ─────────────────────────────────────────────
    folium.TileLayer(
        tiles="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
        attr="PedSafe AI City-OS",
        name="Cyber Dark",
        max_zoom=19,
    ).add_to(m)

    # ── CSS Animation Injection for pulsing markers ─────────────────────────────
    css_injection = """
    <style>
    @keyframes pulse-red {
        0% { box-shadow: 0 0 0 0 rgba(255, 59, 92, 0.7); }
        70% { box-shadow: 0 0 0 15px rgba(255, 59, 92, 0); }
        100% { box-shadow: 0 0 0 0 rgba(255, 59, 92, 0); }
    }
    @keyframes pulse-green {
        0% { box-shadow: 0 0 0 0 rgba(0, 255, 136, 0.7); }
        70% { box-shadow: 0 0 0 15px rgba(0, 255, 136, 0); }
        100% { box-shadow: 0 0 0 0 rgba(0, 255, 136, 0); }
    }
    .neon-marker-red {
        animation: pulse-red 2s infinite;
    }
    .neon-marker-green {
        animation: pulse-green 3s infinite;
    }
    </style>
    """
    m.get_root().html.add_child(folium.Element(css_injection))

    # ── Optional heatmap (neon overlay) ─────────────────────────────────────────
    if show_heatmap or future_vision:
        if future_vision:
            # Future vision shows a soft green heatmap everywhere
            heat_data = [[r.lat, r.lon, 1.0] for _, r in df.iterrows()]
            gradient = {"0.4": "#004d29", "0.6": "#00ff88", "1.0": "#a7f3d0"}
        else:
            heat_data = [[r.lat, r.lon, r.danger_score / 10] for _, r in df.iterrows()]
            gradient = {"0.4": "#00d4ff", "0.6": "#7c3aed", "1.0": "#ff3b5c"}
            
        HeatMap(heat_data, radius=30, blur=25, max_zoom=13, gradient=gradient).add_to(m)

    # ── Risk markers ────────────────────────────────────────────────────────────
    filtered = df if filter_risk == "ALL" else df[df["ai_label"] == filter_risk]

    for _, row in filtered.iterrows():
        # In future vision, all markers become low risk / redesigned
        if future_vision:
            color = "#00ff88"
            is_red = False
            is_green = True
            display_score = round(max(1.0, row['danger_score'] * 0.3), 1) # simulate redesign
            css_class = "neon-marker-green"
        else:
            color = _risk_color(row["danger_score"])
            is_red = row["danger_score"] >= 7.0
            is_green = row["danger_score"] < 4.5
            display_score = row['danger_score']
            css_class = "neon-marker-red" if is_red else "neon-marker-green" if is_green else ""

        icon_html = f"""
        <div class="{css_class}" style="
            background: rgba(15,23,42,0.9);
            border-radius: 50%;
            width: 28px;
            height: 28px;
            border: 2px solid {color};
            box-shadow: 0 0 10px {color}, inset 0 0 8px {color};
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 10px;
            color: {color};
            font-family: 'JetBrains Mono', monospace;
            font-weight: 800;
            text-shadow: 0 0 4px {color};
            ">
            {int(display_score)}
        </div>"""

        icon = folium.DivIcon(
            html=icon_html,
            icon_size=(28, 28),
            icon_anchor=(14, 14),
        )

        popup = folium.Popup(
            folium.IFrame(_popup_html(row, redesigned=future_vision), width=310, height=260),
            max_width=320,
        )
        folium.Marker(
            location=[row["lat"], row["lon"]],
            popup=popup,
            tooltip=f"NODE: {row['name']} | CRIT: {display_score}/10",
            icon=icon,
        ).add_to(m)

    # ── Legend ──────────────────────────────────────────────────────────────────
    if not future_vision:
        legend_html = """
        <div style="position:fixed;bottom:30px;left:30px;z-index:1000;
                    background:rgba(3,7,18,0.85);border:1px solid rgba(0,212,255,0.3);
                    border-radius:12px;padding:16px;color:#f0f9ff;font-family:'Space Grotesk',sans-serif;
                    backdrop-filter:blur(8px);box-shadow:0 8px 32px rgba(0,0,0,0.5);">
        <b style="font-size:12px;color:#00d4ff;letter-spacing:1px;">SYSTEM THREAT LEVEL</b><br>
        <div style="margin-top:10px;font-size:12px;font-family:'JetBrains Mono',monospace;">
            <div style="display:flex;align-items:center;margin-bottom:6px;">
            <span style="background:#ff3b5c;box-shadow:0 0 8px #ff3b5c;border-radius:50%;display:inline-block;width:10px;height:10px;margin-right:8px"></span>
            CRITICAL ≥ 7.0
            </div>
            <div style="display:flex;align-items:center;margin-bottom:6px;">
            <span style="background:#ffb800;box-shadow:0 0 8px #ffb800;border-radius:50%;display:inline-block;width:10px;height:10px;margin-right:8px"></span>
            ELEVATED 4.5–7
            </div>
            <div style="display:flex;align-items:center;">
            <span style="background:#00ff88;box-shadow:0 0 8px #00ff88;border-radius:50%;display:inline-block;width:10px;height:10px;margin-right:8px"></span>
            STABLE < 4.5
            </div>
        </div>
        </div>
        """
        m.get_root().html.add_child(folium.Element(legend_html))

    return m

def build_redesign_comparison_map(
    before_row: pd.Series,
    after_data: dict,
) -> folium.Map:
    """
    Side-by-side view: before marker (red) + after marker (green) at the same location.
    """
    center = [before_row["lat"], before_row["lon"]]
    m = folium.Map(location=center, zoom_start=17, tiles=None)

    folium.TileLayer(
        tiles="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
        attr="PedSafe AI City-OS",
    ).add_to(m)
    
    css_injection = """
    <style>
    @keyframes pulse-green {
        0% { box-shadow: 0 0 0 0 rgba(0, 255, 136, 0.7); }
        70% { box-shadow: 0 0 0 20px rgba(0, 255, 136, 0); }
        100% { box-shadow: 0 0 0 0 rgba(0, 255, 136, 0); }
    }
    .sim-marker {
        animation: pulse-green 2s infinite;
    }
    </style>
    """
    m.get_root().html.add_child(folium.Element(css_injection))

    # Before
    icon_red = folium.DivIcon(
        html=f"""<div style="background:rgba(255,59,92,0.2);border:2px dashed #ff3b5c;border-radius:50%;width:30px;height:30px;display:flex;align-items:center;justify-content:center;color:#ff3b5c;font-size:10px;font-weight:bold;">PRE</div>""",
        icon_size=(30, 30), icon_anchor=(15, 15)
    )
    folium.Marker(
        location=[before_row["lat"] - 0.0003, before_row["lon"]],
        tooltip=f"CURRENT: Criticality {before_row['danger_score']}/10",
        popup=folium.Popup(_popup_html(before_row, redesigned=False), max_width=320),
        icon=icon_red
    ).add_to(m)

    # After — inject redesigned values temporarily
    merged = before_row.copy()
    for k, v in after_data.items():
        merged[k] = v

    icon_green = folium.DivIcon(
        html=f"""<div class="sim-marker" style="background:rgba(0,255,136,0.2);border:2px solid #00ff88;border-radius:50%;width:30px;height:30px;display:flex;align-items:center;justify-content:center;color:#00ff88;font-size:10px;font-weight:bold;box-shadow:0 0 15px #00ff88;">POST</div>""",
        icon_size=(30, 30), icon_anchor=(15, 15)
    )
    folium.Marker(
        location=[before_row["lat"] + 0.0003, before_row["lon"]],
        tooltip=f"SIMULATED: Criticality {after_data.get('redesigned_danger', '?')}/10",
        popup=folium.Popup(_popup_html(merged, redesigned=True), max_width=320),
        icon=icon_green
    ).add_to(m)

    return m
