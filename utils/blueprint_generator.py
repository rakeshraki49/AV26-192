"""PedSafe AI — AI Blueprint Generator (v2 with real dimensions)"""


def _tree(x, y, redesigned=False):
    c = '#22c55e' if redesigned else '#4d7c0f'
    return (f'<rect x="{x-2}" y="{y-26}" width="4" height="26" fill="#78350f"/>'
            f'<circle cx="{x}" cy="{y-32}" r="15" fill="{c}" opacity="0.85"/>'
            f'<circle cx="{x-7}" cy="{y-24}" r="10" fill="{c}" opacity="0.65"/>'
            f'<circle cx="{x+7}" cy="{y-24}" r="10" fill="{c}" opacity="0.65"/>')


def _signal(x, y, smart=False):
    g = '#00ff88' if smart else '#22c55e'
    return (f'<rect x="{x-1}" y="{y}" width="3" height="60" fill="#475569"/>'
            f'<rect x="{x-10}" y="{y}" width="22" height="48" rx="4" fill="#0f172a" stroke="#334155" stroke-width="1"/>'
            f'<circle cx="{x+1}" cy="{y+11}" r="6" fill="#ff3b5c"/>'
            f'<circle cx="{x+1}" cy="{y+24}" r="6" fill="#f59e0b"/>'
            f'<circle cx="{x+1}" cy="{y+37}" r="6" fill="{g}"/>'
            + (f'<rect x="{x-9}" y="{y+43}" width="20" height="3" rx="1" fill="#00d4ff" opacity="0.9"/>' if smart else ''))


def _car(x, y, color, right=True):
    f = '' if right else f'transform="scale(-1,1) translate({-2*x-40},0)"'
    return (f'<g {f}><rect x="{x}" y="{y}" width="40" height="18" rx="4" fill="{color}" opacity="0.8"/>'
            f'<rect x="{x+5}" y="{y-9}" width="28" height="13" rx="3" fill="{color}" opacity="0.55"/>'
            f'<circle cx="{x+8}" cy="{y+18}" r="5" fill="#1e293b" stroke="#475569"/>'
            f'<circle cx="{x+30}" cy="{y+18}" r="5" fill="#1e293b" stroke="#475569"/></g>')


def _dim_arrow(x1, y, x2, label, color='#64748b'):
    mid = (x1 + x2) // 2
    return (f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{color}" stroke-width="1"/>'
            f'<line x1="{x1}" y1="{y-5}" x2="{x1}" y2="{y+5}" stroke="{color}" stroke-width="1"/>'
            f'<line x1="{x2}" y1="{y-5}" x2="{x2}" y2="{y+5}" stroke="{color}" stroke-width="1"/>'
            f'<text x="{mid}" y="{y-7}" text-anchor="middle" fill="{color}" font-size="9" font-family="JetBrains Mono,monospace">{label}</text>')


def generate_blueprint_svg(row: dict, after: dict = None, geom: dict = None) -> str:
    """
    Generate SVG cross-section blueprint with real NACTO dimensions.
    `geom` = output from geometry_optimizer.optimize_street_geometry()
    """
    redesigned = after is not None or (geom is not None and 'after' in (geom or {}))
    name = row.get('name', 'Intersection')

    # Geometry from optimizer or defaults
    if geom:
        g_before = geom['before']
        g_after  = geom['after']
        sw_m    = g_after['sidewalk_m']    if redesigned else g_before['sidewalk_m']
        nl      = g_after['num_lanes']     if redesigned else g_before['num_lanes']
        cycle_m = g_after['cycling_m']     if redesigned else g_before.get('cycling_m', 0)
        trees   = g_after['trees_added']   if redesigned else 0
        total_w_m = g_after['road_width_m'] if redesigned else g_before['road_width_m']
    else:
        sw_m    = float(row.get('sidewalk_width', 1.0)) if not redesigned else 3.0
        nl      = int(row.get('num_lanes', 4))           if not redesigned else max(2, int(row.get('num_lanes',4))-1)
        cycle_m = 0.0                                    if not redesigned else 2.0
        trees   = 0                                      if not redesigned else 2
        total_w_m = float(row.get('road_width', 14))

    has_fp  = redesigned or row.get('has_footpath', False)
    has_cr  = redesigned or row.get('has_crossing', False)
    has_sig = redesigned or row.get('has_signals', False)
    has_lt  = redesigned or row.get('has_lighting', False)
    has_ramp= redesigned or row.get('has_ramp', False)
    danger  = float((after or row).get('redesigned_danger' if redesigned else 'danger_score', 5))
    sustain = float((after or row).get('redesigned_sustainability' if redesigned else 'sustainability_score', 50))
    access  = float((after or row).get('redesigned_accessibility' if redesigned else 'accessibility_score', 50))

    W, H = 900, 490
    road_y = 200
    road_h = 155
    road_bottom = road_y + road_h
    DIM_Y = road_bottom + 32

    # ── Scale factor: map meters to SVG pixels ─────────────────────────────
    avail_w = W - 60
    px_per_m = avail_w / max(total_w_m, 10)

    sw_px   = max(50, int(sw_m   * px_per_m))
    cycle_px= max(0,  int(cycle_m* px_per_m)) if cycle_m > 0 else 0
    lane_px = max(55, int(((total_w_m - sw_m*2 - cycle_m*2) / max(nl,1)) * px_per_m))
    road_px = lane_px * nl

    total_px = sw_px*2 + cycle_px*2 + road_px
    ox = (W - total_px) // 2

    lsw_x  = ox
    lcl_x  = lsw_x + sw_px
    rd_x   = lcl_x + cycle_px
    rd_end = rd_x + road_px
    rcl_x  = rd_end
    rsw_x  = rcl_x + cycle_px
    mid_x  = rd_x + road_px // 2

    sw_fill   = '#1a3a28' if has_fp else '#2a1414'
    sw_stroke = '#00ff88' if has_fp else '#ff3b5c'
    status_color = '#00ff88' if redesigned else '#ff3b5c'
    status_label = 'OPTIMIZED 2030' if redesigned else 'CURRENT STATE'

    p = []
    p.append(f'<svg width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg">')
    p.append('<defs>'
             '<filter id="gl"><feGaussianBlur stdDeviation="2.5" result="b"/>'
             '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
             '<filter id="gl2"><feGaussianBlur stdDeviation="6" result="b"/>'
             '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
             '</defs>')
    # BG + grid
    p.append(f'<rect width="{W}" height="{H}" fill="#030712"/>')
    for gx in range(0,W,60): p.append(f'<line x1="{gx}" y1="0" x2="{gx}" y2="{H}" stroke="#0a1225" stroke-width="1"/>')
    for gy in range(0,H,60): p.append(f'<line x1="0" y1="{gy}" x2="{W}" y2="{gy}" stroke="#0a1225" stroke-width="1"/>')

    # Title
    p.append(f'<text x="{W//2}" y="28" text-anchor="middle" fill="{status_color}" font-size="13" font-weight="bold" font-family="Space Grotesk,sans-serif" letter-spacing="2">{name.upper()} — {status_label}</text>')
    p.append(f'<text x="{W//2}" y="46" text-anchor="middle" fill="#334155" font-size="10" font-family="JetBrains Mono,monospace" letter-spacing="1">NACTO-COMPLIANT STREET CROSS-SECTION BLUEPRINT | SCALE PROPORTIONAL</text>')

    # Glow line under title
    p.append(f'<line x1="{W//2-180}" y1="54" x2="{W//2+180}" y2="54" stroke="{status_color}" stroke-width="0.5" opacity="0.4"/>')

    # Buildings
    bh = 100
    by = road_y - bh - 8
    p.append(f'<rect x="0" y="{by}" width="{lsw_x-4}" height="{bh}" rx="2" fill="#0b1625" stroke="#1e3a5f" stroke-width="1"/>')
    for wx in range(6, max(6, lsw_x-14), 18):
        for wy in range(10, bh-12, 22):
            wc = '#ffd70055' if has_lt else '#111827'
            p.append(f'<rect x="{wx}" y="{by+wy}" width="10" height="7" rx="1" fill="{wc}"/>')
    rb_x = rsw_x + sw_px + 4
    rb_w = W - rb_x
    if rb_w > 10:
        p.append(f'<rect x="{rb_x}" y="{by}" width="{rb_w}" height="{bh}" rx="2" fill="#0b1625" stroke="#1e3a5f" stroke-width="1"/>')
        for wx in range(rb_x+5, W-10, 18):
            for wy in range(10, bh-12, 22):
                wc = '#ffd70055' if has_lt else '#111827'
                p.append(f'<rect x="{wx}" y="{by+wy}" width="10" height="7" rx="1" fill="{wc}"/>')

    # ── Left sidewalk ──────────────────────────────────────────────────────
    p.append(f'<rect x="{lsw_x}" y="{road_y}" width="{sw_px}" height="{road_h}" fill="{sw_fill}" stroke="{sw_stroke}" stroke-width="2"/>')
    if redesigned:
        for ty in range(road_y+14, road_bottom-4, 20):
            p.append(f'<circle cx="{lsw_x+14}" cy="{ty}" r="3" fill="#ffd700" opacity="0.7"/>')
        for tx in range(lsw_x+6, lsw_x+sw_px-4, 14):
            p.append(f'<line x1="{tx}" y1="{road_y}" x2="{tx}" y2="{road_bottom}" stroke="#00ff8818" stroke-width="1"/>')

    # ── Left cycle lane ────────────────────────────────────────────────────
    if cycle_px > 0:
        p.append(f'<rect x="{lcl_x}" y="{road_y}" width="{cycle_px}" height="{road_h}" fill="#061820" stroke="#00d4ff" stroke-width="2"/>')
        cmx = lcl_x + cycle_px // 2
        for ay in range(road_y+28, road_bottom-18, 50):
            p.append(f'<text x="{cmx}" y="{ay}" text-anchor="middle" fill="#00d4ff" font-size="16" opacity="0.8">↑</text>')
        p.append(f'<text x="{cmx}" y="{road_y+road_h//2+6}" text-anchor="middle" font-size="15" fill="#00d4ff">🚲</text>')

    # ── Road surface ────────────────────────────────────────────────────────
    p.append(f'<rect x="{rd_x}" y="{road_y}" width="{road_px}" height="{road_h}" fill="#111827"/>')
    p.append(f'<rect x="{rd_x}" y="{road_y}" width="{road_px}" height="{road_h//3}" fill="#151e2d" opacity="0.4"/>')
    # Lane markings
    for i in range(1, nl):
        lx = rd_x + i*lane_px
        if abs(lx - mid_x) < 6: continue
        for sy in range(road_y+12, road_bottom-10, 28):
            p.append(f'<rect x="{lx-1}" y="{sy}" width="2" height="14" fill="rgba(255,255,255,0.28)"/>')
    # Center divider
    p.append(f'<rect x="{mid_x-3}" y="{road_y}" width="6" height="{road_h}" fill="#f59e0b" opacity="0.45"/>')
    p.append(f'<rect x="{mid_x-1}" y="{road_y}" width="2" height="{road_h}" fill="#fcd34d" opacity="0.7"/>')
    # Edge lines
    p.append(f'<rect x="{rd_x}" y="{road_y}" width="3" height="{road_h}" fill="rgba(255,255,255,0.5)"/>')
    p.append(f'<rect x="{rd_end-3}" y="{road_y}" width="3" height="{road_h}" fill="rgba(255,255,255,0.5)"/>')

    # Vehicles
    car_y1 = road_y + road_h//4 - 9
    car_y2 = road_y + 3*road_h//4 - 9
    if redesigned:
        p.append(_car(rd_x+50, car_y1, '#00d4ff', True))
        p.append(_car(rd_end-100, car_y2, '#00ff88', False))
    else:
        p.append(_car(rd_x+20, car_y1, '#3b82f6', True))
        p.append(_car(rd_x+130, car_y1, '#6366f1', True))
        p.append(_car(rd_end-80, car_y2, '#ef4444', False))
        p.append(_car(rd_end-210, car_y2, '#dc2626', False))

    # Crossing
    if has_cr:
        cx_start = rd_x + road_px//3
        cr_color = '#fcd34d' if redesigned else '#fcd34d77'
        for i in range(5):
            p.append(f'<rect x="{cx_start+i*16}" y="{road_y}" width="8" height="{road_h}" fill="{cr_color}" opacity="0.45"/>')
        if redesigned:
            for i in range(5):
                p.append(f'<circle cx="{cx_start+i*16+4}" cy="{road_y+5}" r="2.5" fill="#00ff88" filter="url(#gl)"/>')
                p.append(f'<circle cx="{cx_start+i*16+4}" cy="{road_bottom-5}" r="2.5" fill="#00ff88" filter="url(#gl)"/>')

    # Speed badge
    spd_text = f"≤30 km/h ZONE" if redesigned else f"{int(row.get('vehicle_speed',50))} km/h"
    spd_color = '#00ff88' if redesigned else '#ff3b5c'
    p.append(f'<rect x="{mid_x-45}" y="{road_y+road_h//2-13}" width="90" height="26" rx="5" fill="rgba(0,0,0,0.7)" stroke="{spd_color}" stroke-width="1"/>')
    p.append(f'<text x="{mid_x}" y="{road_y+road_h//2+4}" text-anchor="middle" fill="{spd_color}" font-size="11" font-weight="bold" font-family="JetBrains Mono,monospace">{spd_text}</text>')

    # ── Right cycle lane ───────────────────────────────────────────────────
    if cycle_px > 0:
        p.append(f'<rect x="{rcl_x}" y="{road_y}" width="{cycle_px}" height="{road_h}" fill="#061820" stroke="#00d4ff" stroke-width="2"/>')
        cmx = rcl_x + cycle_px // 2
        for ay in range(road_y+28, road_bottom-18, 50):
            p.append(f'<text x="{cmx}" y="{ay}" text-anchor="middle" fill="#00d4ff" font-size="16" opacity="0.8">↓</text>')
        p.append(f'<text x="{cmx}" y="{road_y+road_h//2+6}" text-anchor="middle" font-size="15" fill="#00d4ff">🚲</text>')

    # ── Right sidewalk ─────────────────────────────────────────────────────
    p.append(f'<rect x="{rsw_x}" y="{road_y}" width="{sw_px}" height="{road_h}" fill="{sw_fill}" stroke="{sw_stroke}" stroke-width="2"/>')
    if redesigned:
        for ty in range(road_y+14, road_bottom-4, 20):
            p.append(f'<circle cx="{rsw_x+sw_px-14}" cy="{ty}" r="3" fill="#ffd700" opacity="0.7"/>')

    # Ramps
    if has_ramp:
        p.append(f'<polygon points="{lsw_x+sw_px},{road_y} {lsw_x+sw_px},{road_y+22} {lsw_x+sw_px-16},{road_y+22}" fill="#f97316"/>')
        p.append(f'<polygon points="{rsw_x},{road_y} {rsw_x},{road_y+22} {rsw_x+16},{road_y+22}" fill="#f97316"/>')

    # Trees
    tree_spots = max(1, trees if redesigned else (1 if row.get('green_cover_pct',0) > 8 else 0))
    for t in range(min(tree_spots, 3)):
        offs = t * (sw_px - 30) // max(min(tree_spots,3)-1, 1)
        p.append(_tree(lsw_x+15+offs, road_y, redesigned))
        p.append(_tree(rsw_x+15+offs, road_y, redesigned))

    # Lighting
    if has_lt:
        lc = '#00d4ff' if redesigned else '#fcd34d'
        for px_pole, side in [(lsw_x+sw_px-6, 'L'), (rsw_x+4, 'R')]:
            p.append(f'<rect x="{px_pole-2}" y="{road_y-75}" width="4" height="75" fill="#475569"/>')
            arm_dir = -1 if side=='L' else 1
            p.append(f'<rect x="{px_pole-2+arm_dir*2}" y="{road_y-77}" width="{arm_dir*20}" height="4" rx="2" fill="#475569"/>')
            lx = px_pole + (arm_dir*12)
            p.append(f'<ellipse cx="{lx}" cy="{road_y-75}" rx="8" ry="5" fill="{lc}" filter="url(#gl)"/>')
            if redesigned:
                p.append(f'<rect x="{lx-10}" y="{road_y-88}" width="20" height="8" rx="1" fill="#1e40af" stroke="#00d4ff" stroke-width="1"/>')

    # Signals
    if has_sig:
        p.append(_signal(rd_x-20, road_y-58, redesigned))
        p.append(_signal(rd_end+5, road_y-58, redesigned))

    # IoT sensors (redesigned only)
    if redesigned:
        for sx in [lsw_x+sw_px//2, mid_x, rsw_x+sw_px//2]:
            p.append(f'<circle cx="{sx}" cy="{road_y-9}" r="5" fill="#7c3aed" stroke="#a78bfa" filter="url(#gl)"/>')
            p.append(f'<circle cx="{sx}" cy="{road_y-9}" r="12" fill="none" stroke="#7c3aed" stroke-width="1" opacity="0.35"/>')

    # ── Dimension annotations ───────────────────────────────────────────────
    p.append(_dim_arrow(lsw_x, DIM_Y, lsw_x+sw_px, f'{sw_m:.1f}m', sw_stroke))
    if cycle_px > 0:
        p.append(_dim_arrow(lcl_x, DIM_Y, lcl_x+cycle_px, f'{cycle_m:.1f}m CYCLE', '#00d4ff'))
    p.append(_dim_arrow(rd_x, DIM_Y, rd_end, f'{nl}×{(total_w_m-sw_m*2-cycle_m*2)/max(nl,1):.1f}m LANES', '#94a3b8'))
    if cycle_px > 0:
        p.append(_dim_arrow(rcl_x, DIM_Y, rcl_x+cycle_px, f'{cycle_m:.1f}m CYCLE', '#00d4ff'))
    p.append(_dim_arrow(rsw_x, DIM_Y, rsw_x+sw_px, f'{sw_m:.1f}m', sw_stroke))
    # Total span
    p.append(_dim_arrow(lsw_x, DIM_Y+22, rsw_x+sw_px, f'TOTAL: {total_w_m:.1f}m', '#475569'))

    # ── Score strip at bottom ──────────────────────────────────────────────
    badges = [
        (20,   "DANGER",        f'{danger:.1f}/10', '#ff3b5c' if danger>=5 else '#00ff88'),
        (220,  "SUSTAINABILITY", f'{sustain:.0f}/100', '#00ff88'),
        (420,  "ACCESSIBILITY",  f'{access:.0f}/100', '#00d4ff'),
        (620,  "AI STATUS",      '⚡ OPTIMIZED' if redesigned else '⚠ CRITICAL', status_color),
    ]
    for bx, lbl, val, col in badges:
        p.append(f'<rect x="{bx}" y="{H-72}" width="185" height="56" rx="8" fill="rgba(15,23,42,0.85)" stroke="{col}33"/>')
        p.append(f'<text x="{bx+12}" y="{H-52}" fill="#475569" font-size="9" font-family="JetBrains Mono,monospace" letter-spacing="1">{lbl}</text>')
        p.append(f'<text x="{bx+12}" y="{H-28}" fill="{col}" font-size="20" font-weight="bold" font-family="Space Grotesk,sans-serif">{val}</text>')

    p.append('</svg>')
    return '\n'.join(p)


def generate_redesign_mermaid(row: dict, gains: dict) -> str:
    name     = row.get('name', 'Intersection')[:22]
    d        = row.get('danger_score', 5)
    level    = 'HIGH RISK 🔴' if d >= 7 else 'MEDIUM RISK 🟡' if d >= 4.5 else 'LOW RISK 🟢'
    trees    = gains.get('trees_added', 0)
    carbon   = gains.get('carbon_saved_per_year_tonnes', 0)
    accidents= gains.get('annual_accidents_saved', 0)
    issues, arrows = [], []
    if not row.get('has_footpath'):  issues.append('NoFP["❌ No Footpath"]');   arrows.append('Issues --> NoFP')
    if not row.get('has_crossing'):  issues.append('NoCR["❌ No Crossing"]');   arrows.append('Issues --> NoCR')
    if not row.get('has_signals'):   issues.append('NoSG["❌ No Signals"]');    arrows.append('Issues --> NoSG')
    if not row.get('has_lighting'):  issues.append('NoLT["❌ No Lighting"]');   arrows.append('Issues --> NoLT')
    if row.get('vehicle_speed',0)>50:issues.append('HiSP["⚡ High Speed"]');   arrows.append('Issues --> HiSP')
    ilines = '\n    '.join(issues)
    alines = '\n    '.join(arrows)
    return f"""flowchart TD
    Start([🌐 {name}]) --> AI{{🤖 PedSafe AI\\nGeometry Analysis}}
    AI --> Risk["{level}\\nScore: {d}/10"]
    Risk --> Issues["🔍 Root Causes"]
    {ilines}
    {alines}
    Issues --> Engine["⚙️ NACTO Optimizer"]
    Engine --> FP["✅ 3m Footpath"]
    Engine --> CR["✅ LED Crossing"]
    Engine --> CL["✅ 2m Cycle Lane"]
    Engine --> TR["✅ +{trees} Trees"]
    FP & CR & CL & TR --> Impact["📊 Impact"]
    Impact --> CO2["🌱 -{carbon}t CO₂/yr"]
    Impact --> ACC["🛡 -{accidents} accidents/yr"]
    Impact --> SDG["🎯 SDG 3 · 11 · 13"]"""


def generate_audit_mermaid(row: dict) -> str:
    """
    FIX 4: Parameterised per-intersection audit flowchart.
    Adapts every node to the selected intersection's actual data.
    """
    name    = row.get('name', 'Intersection')[:28]
    d       = row.get('danger_score', 5.0)
    sw      = row.get('sidewalk_width', 0.0)
    speed   = row.get('vehicle_speed', 50.0)
    flood   = row.get('flood_risk', 'MEDIUM')

    fp_status   = f"✅ Present ({sw}m)"  if sw >= 1.8 else f"⚠️ Narrow ({sw}m)" if sw > 0 else "❌ MISSING"
    cr_status   = "✅ Present"           if row.get('has_crossing')    else "❌ MISSING"
    tac_status  = "✅ Present"           if row.get('has_tactile')     else "❌ MISSING"
    cy_status   = "✅ Present"           if row.get('has_cycle_lane', False) else "❌ MISSING"
    lt_status   = "✅ Lit"               if row.get('has_lighting')    else "❌ Unlit"
    drain_status= "⚠️ HIGH RISK"         if flood == 'HIGH'            else "✅ Adequate"

    return f"""flowchart TD
    A["{name}\\nDanger: {d}/10"] --> B["Pedestrian Audit"]
    B --> C["Footpath: {fp_status}"]
    B --> D["Crossing: {cr_status}"]
    B --> E["Tactile Paving: {tac_status}"]
    A --> F["Mobility Audit"]
    F --> G["Cycle Lane: {cy_status}"]
    F --> H["Lighting: {lt_status}"]
    H --> H2["Speed: {speed:.0f} km/h"]
    A --> I["Flood Audit"]
    I --> J["Drainage: {drain_status}"]
    C --> K["IRC:103 Action Plan"]
    D --> K
    E --> K
    G --> K"""


def get_sdg_html(gains: dict) -> str:
    sdgs = [
        ("SDG 3",  "Good Health",          f"Saves {gains.get('annual_accidents_saved',0)} accidents/yr", "#ef4444"),
        ("SDG 11", "Sustainable Cities",   f"{gains.get('carbon_saved_per_year_tonnes',0)}t CO₂ cut",    "#f59e0b"),
        ("SDG 13", "Climate Action",       f"+{gains.get('trees_added',0)} trees planted",               "#22c55e"),
        ("SDG 10", "Reduced Inequalities", "Universal accessibility added",                               "#8b5cf6"),
    ]
    cards = "".join(
        f'<div style="background:rgba(15,23,42,0.8);border:1px solid {c}33;border-left:3px solid {c};'
        f'border-radius:8px;padding:10px 14px;flex:1;min-width:150px;">'
        f'<div style="font-size:0.68rem;color:{c};font-weight:700;letter-spacing:1px;">{code}</div>'
        f'<div style="color:#f0f9ff;font-weight:600;font-size:0.82rem;margin:3px 0;">{name}</div>'
        f'<div style="font-family:JetBrains Mono,monospace;color:#94a3b8;font-size:0.75rem;">{val}</div></div>'
        for code, name, val, c in sdgs
    )
    return f'<div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:12px;">{cards}</div>'
