"""
HTML5 Canvas Street Animator — runs entirely in browser via requestAnimationFrame.
Supports three modes:
  live      — one animated scene with Python-controlled parameters
  transform — one scene with embedded slider for smooth before→after interpolation
  compare   — two animated scenes side-by-side (before | after), both live
"""

# ─── Shared JS drawing engine (injected into every HTML page) ────────────────
_DRAW_ENGINE = r"""
// ── Colour palette ────────────────────────────────────────────────────────────
const C = {
  ground:     '#0f172a',
  road:       '#1c1c2e',
  footpath:   '#c8b89a',
  green:      '#16a34a',
  cycle:      '#1e3a8a',
  centerLine: '#facc15',
  laneLine:   'rgba(255,255,255,0.35)',
  crosswalk:  '#f8fafc',
  vehicleCols:['#dc2626','#1d4ed8','#15803d','#d97706','#7c3aed','#0891b2'],
  pedestrian: '#f97316',
  cyclist:    '#3b82f6',
  tree:       '#15803d',
  treeTrunk:  '#713f12',
  light:      '#fef9c3',
  pole:       '#475569',
};

function lerp(a, b, t) { return a + (b - a) * t; }

// Build a layout dict from raw params
function makeLayout(fp, cy, gr, lanes, roadW) {
  const carriageway = roadW * 0.6;
  return { fp, cy, gr, lanes, carriageway, totalW: fp*2 + cy*2 + gr*2 + carriageway, roadW };
}

// Draw a full street scene onto a canvas context.
// cx/cy = top-left origin inside ctx (for split-screen), w/h = allocated area
function drawScene(ctx, layout, t, ox, oy, w, h, entities, label, labelColor) {
  const scale = w / layout.totalW;
  const fpPx  = layout.fp * scale;
  const grPx  = layout.gr * scale;
  const cyPx  = layout.cy * scale;
  const carPx = layout.carriageway * scale;
  const laneW = carPx / Math.max(1, layout.lanes);

  // absolute x positions within the allocated strip
  const fpLx  = ox;
  const grLx  = ox + fpPx;
  const cyLx  = ox + fpPx + grPx;
  const carX  = ox + fpPx + grPx + cyPx;
  const cyRx  = carX + carPx;
  const grRx  = cyRx + cyPx;
  const fpRx  = grRx + grPx;

  // Background
  ctx.fillStyle = C.ground;
  ctx.fillRect(ox, oy, w, h);

  // Footpaths
  ctx.fillStyle = C.footpath;
  ctx.fillRect(fpLx, oy, fpPx, h);
  ctx.fillRect(fpRx, oy, fpPx, h);

  // Green zones
  if (grPx > 2) {
    ctx.fillStyle = C.green;
    ctx.fillRect(grLx, oy, grPx, h);
    ctx.fillRect(grRx, oy, grPx, h);
  }

  // Cycle tracks
  if (cyPx > 2) {
    ctx.fillStyle = C.cycle;
    ctx.fillRect(cyLx, oy, cyPx, h);
    ctx.fillRect(cyRx, oy, cyPx, h);
    ctx.strokeStyle = '#60a5fa';
    ctx.lineWidth = 1.5;
    ctx.setLineDash([10, 14]);
    ctx.beginPath(); ctx.moveTo(cyLx+cyPx/2, oy); ctx.lineTo(cyLx+cyPx/2, oy+h); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(cyRx+cyPx/2, oy); ctx.lineTo(cyRx+cyPx/2, oy+h); ctx.stroke();
    ctx.setLineDash([]);
  }

  // Carriageway
  ctx.fillStyle = C.road;
  ctx.fillRect(carX, oy, carPx, h);

  // Lane markings
  ctx.strokeStyle = C.laneLine;
  ctx.lineWidth = 2;
  ctx.setLineDash([18, 14]);
  for (let i = 1; i < layout.lanes; i++) {
    const lx = carX + laneW * i;
    ctx.beginPath(); ctx.moveTo(lx, oy); ctx.lineTo(lx, oy+h); ctx.stroke();
  }
  ctx.setLineDash([]);

  // Center line
  ctx.strokeStyle = C.centerLine;
  ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(carX+carPx/2, oy); ctx.lineTo(carX+carPx/2, oy+h); ctx.stroke();

  // Crosswalk at midpoint
  ctx.fillStyle = C.crosswalk;
  for (let s = 0; s < 8; s++) {
    const sw = carPx / 16;
    ctx.fillRect(carX + s*(carPx/8), oy+h/2-26, sw, 52);
  }

  // Road edges
  ctx.strokeStyle = 'rgba(255,255,255,0.12)';
  ctx.lineWidth = 2;
  ctx.setLineDash([]);
  ctx.beginPath(); ctx.moveTo(carX, oy); ctx.lineTo(carX, oy+h); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(carX+carPx, oy); ctx.lineTo(carX+carPx, oy+h); ctx.stroke();

  // Trees in green zone
  if (grPx > 8) {
    for (let ty = oy+50; ty < oy+h; ty += 90) {
      drawTree(ctx, grLx+grPx/2, ty);
      drawTree(ctx, grRx+grPx/2, ty);
    }
  }

  // Street lights
  for (let ly = oy+50; ly < oy+h; ly += 110) {
    drawLight(ctx, fpLx+fpPx-8, ly);
    drawLight(ctx, fpRx+8, ly);
  }

  // ── Moving entities ────────────────────────────────────────────────
  entities.vehicles.forEach(v => {
    v.y += v.speed * 60 / 60;  // advance per frame
    if (v.speed > 0 && v.y > oy+h+60) v.y = oy-60;
    if (v.speed < 0 && v.y < oy-60)   v.y = oy+h+60;
    const lx = carX + laneW * v.lane + laneW/2;
    drawVehicle(ctx, lx, v.y, v.w, v.h, v.color);
  });

  entities.peds.forEach(p => {
    p.y += p.speed * 60 / 60;
    if (p.speed > 0 && p.y > oy+h+30) p.y = oy-30;
    if (p.speed < 0 && p.y < oy-30)   p.y = oy+h+30;
    const px = p.side === 'L' ? fpLx+fpPx*0.5 : fpRx+fpPx*0.5;
    if (fpPx > 8) drawPedestrian(ctx, px, p.y, t);
  });

  entities.cyclists.forEach(cy2 => {
    cy2.y += cy2.speed * 60 / 60;
    if (cy2.speed > 0 && cy2.y > oy+h+30) cy2.y = oy-30;
    if (cy2.speed < 0 && cy2.y < oy-30)   cy2.y = oy+h+30;
    const cx = cy2.side === 'L' ? cyLx+cyPx/2 : cyRx+cyPx/2;
    if (cyPx > 8) drawCyclist(ctx, cx, cy2.y);
  });

  // ── Zone labels ───────────────────────────────────────────────────
  ctx.font = 'bold 9px monospace';
  ctx.textAlign = 'center';
  ctx.fillStyle = 'rgba(148,163,184,0.85)';
  if (fpPx > 28) { ctx.fillText('FOOTPATH', fpLx+fpPx/2, oy+13); ctx.fillText('FOOTPATH', fpRx+fpPx/2, oy+13); }
  if (grPx > 28) { ctx.fillText('GREEN', grLx+grPx/2, oy+13); ctx.fillText('GREEN', grRx+grPx/2, oy+13); }
  if (cyPx > 28) { ctx.fillText('CYCLE', cyLx+cyPx/2, oy+13); ctx.fillText('CYCLE', cyRx+cyPx/2, oy+13); }
  ctx.fillStyle = 'rgba(0,212,255,0.9)';
  ctx.fillText('CARRIAGEWAY', carX+carPx/2, oy+13);

  // Width labels at bottom
  ctx.font = 'bold 8px monospace';
  ctx.fillStyle = 'rgba(100,116,139,0.9)';
  if (fpPx > 20) ctx.fillText(layout.fp.toFixed(1)+'m', fpLx+fpPx/2, oy+h-5);
  if (grPx > 20) ctx.fillText(layout.gr.toFixed(1)+'m', grLx+grPx/2, oy+h-5);
  if (cyPx > 20) ctx.fillText(layout.cy.toFixed(1)+'m', cyLx+cyPx/2, oy+h-5);
  ctx.fillStyle='rgba(0,212,255,0.8)';
  ctx.fillText(layout.carriageway.toFixed(1)+'m', carX+carPx/2, oy+h-5);

  // Panel label (BEFORE / AFTER)
  if (label) {
    ctx.save();
    ctx.font = 'bold 13px "Space Grotesk", sans-serif';
    ctx.fillStyle = labelColor || '#00d4ff';
    ctx.textAlign = 'center';
    ctx.fillText(label, ox + w/2, oy + h - 20);
    ctx.restore();
  }
}

// ── Individual element renderers ──────────────────────────────────────────────
function drawVehicle(ctx, cx, cy, w, h, color) {
  ctx.fillStyle = color;
  ctx.beginPath();
  if (ctx.roundRect) ctx.roundRect(cx-w/2, cy-h/2, w, h, 4);
  else ctx.rect(cx-w/2, cy-h/2, w, h);
  ctx.fill();
  ctx.fillStyle = 'rgba(200,230,255,0.55)';
  ctx.fillRect(cx-w/2+3, cy-h/2+5,  w-6, h*0.27);
  ctx.fillRect(cx-w/2+3, cy+h/2-h*0.27-4, w-6, h*0.22);
  ctx.fillStyle = '#111';
  [[-w/2+1,-h/2+3],[w/2-6,-h/2+3],[-w/2+1,h/2-9],[w/2-6,h/2-9]].forEach(([dx,dy])=>{
    ctx.fillRect(cx+dx, cy+dy, 5, 6);
  });
}

function drawPedestrian(ctx, cx, cy, t) {
  const swing = Math.sin(t * 8) * 4;
  ctx.fillStyle = '#f97316';
  ctx.beginPath(); ctx.ellipse(cx, cy, 5, 9, 0, 0, Math.PI*2); ctx.fill();
  ctx.fillStyle = '#fbbf24';
  ctx.beginPath(); ctx.arc(cx, cy-13, 5, 0, Math.PI*2); ctx.fill();
  ctx.strokeStyle = '#f97316';
  ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(cx, cy+7); ctx.lineTo(cx-swing, cy+18); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(cx, cy+7); ctx.lineTo(cx+swing, cy+18); ctx.stroke();
}

function drawCyclist(ctx, cx, cy) {
  ctx.strokeStyle = '#3b82f6';
  ctx.lineWidth = 2;
  ctx.beginPath(); ctx.arc(cx-7, cy+8, 7, 0, Math.PI*2); ctx.stroke();
  ctx.beginPath(); ctx.arc(cx+7, cy+8, 7, 0, Math.PI*2); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(cx-7,cy+8); ctx.lineTo(cx,cy-4); ctx.lineTo(cx+7,cy+8); ctx.stroke();
  ctx.fillStyle = '#3b82f6';
  ctx.beginPath(); ctx.arc(cx, cy-9, 5, 0, Math.PI*2); ctx.fill();
}

function drawTree(ctx, cx, cy) {
  ctx.fillStyle = '#713f12';
  ctx.fillRect(cx-3, cy, 6, 14);
  ctx.fillStyle = '#15803d';
  ctx.beginPath(); ctx.arc(cx, cy-4, 11, 0, Math.PI*2); ctx.fill();
}

function drawLight(ctx, cx, cy) {
  ctx.fillStyle = '#475569';
  ctx.fillRect(cx-2, cy-28, 4, 28);
  ctx.fillStyle = '#fef9c3';
  ctx.beginPath(); ctx.arc(cx, cy-30, 5, 0, Math.PI*2); ctx.fill();
}

// ── Entity factory ────────────────────────────────────────────────────────────
function makeEntities(layout, oy, h, speedMult) {
  const sm = speedMult || 1;
  const laneW = layout.carriageway * 1 / Math.max(1, layout.lanes);
  const veh = [];
  for (let i = 0; i < Math.min(layout.lanes, 6); i++) {
    veh.push({
      lane: i,
      y: oy + Math.random()*h,
      speed: (0.4 + i*0.18) * sm * (i%2===0 ? 1 : -1),
      color: C.vehicleCols[i % C.vehicleCols.length],
      w: 20, h: 36,
    });
  }
  const peds = [];
  if (layout.fp >= 1.2) {
    for (let i = 0; i < 3; i++) {
      peds.push({ side: i%2===0?'L':'R', y: oy+Math.random()*h,
        speed: (0.07+i*0.04)*sm*(i%2===0?1:-1) });
    }
  }
  const cycs = [];
  if (layout.cy >= 0.5) {
    for (let i = 0; i < 2; i++) {
      cycs.push({ side: i%2===0?'L':'R', y: oy+Math.random()*h,
        speed: (0.22+i*0.10)*sm*(i%2===0?1:-1) });
    }
  }
  return { vehicles: veh, peds, cyclists: cycs };
}
"""


def build_street_canvas_html(
    road_width=14.0, footpath_width=2.5, cycle_width=2.0, green_width=2.0,
    num_lanes=4, vehicle_speed=50.0, show_pedestrians=True, show_cyclists=True,
    street_name="Street", mode="live", height_px=520,
) -> str:
    """Single-scene canvas: live or transform mode."""

    sm = vehicle_speed / 50.0
    show_ped = 'true' if show_pedestrians else 'false'
    show_cyc = 'true' if show_cyclists else 'false'

    transform_bar = ""
    if mode == "transform":
        transform_bar = """
<div id="transform-bar">
  <label>⚠️ EXISTING</label>
  <input type="range" id="tslider" min="0" max="100" value="0">
  <label>✨ OPTIMIZED</label>
  <span id="tpct">0%</span>
</div>"""

    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<style>
* {{ margin:0;padding:0;box-sizing:border-box; }}
body {{ background:#060b18;font-family:'Space Grotesk',sans-serif;overflow:hidden; }}
canvas {{ display:block; }}
#ui {{ position:absolute;top:10px;left:10px;right:10px;display:flex;justify-content:space-between;pointer-events:none; }}
.badge {{ background:rgba(0,212,255,0.15);border:1px solid rgba(0,212,255,0.5);color:#00d4ff;
          padding:4px 12px;border-radius:20px;font-size:11px;font-weight:700;letter-spacing:1px; }}
.badge-g {{ background:rgba(0,255,136,0.15);border-color:rgba(0,255,136,0.5);color:#00ff88; }}
#stats {{ position:absolute;bottom:36px;right:10px;background:rgba(6,11,24,0.9);
          border:1px solid rgba(255,255,255,0.1);border-radius:10px;padding:8px 12px;
          font-size:11px;color:#94a3b8; }}
#stats span {{ color:#00d4ff;font-weight:800; }}
#transform-bar {{ position:absolute;bottom:6px;left:50%;transform:translateX(-50%);
  background:rgba(6,11,24,0.9);border:1px solid rgba(0,212,255,0.3);border-radius:12px;
  padding:8px 16px;display:flex;align-items:center;gap:10px;min-width:300px;pointer-events:auto; }}
#transform-bar label {{ color:#94a3b8;font-size:11px;font-weight:700;white-space:nowrap; }}
#tslider {{ flex:1;accent-color:#00d4ff;cursor:pointer; }}
#tpct {{ color:#00d4ff;font-size:12px;font-weight:800;min-width:34px;text-align:right; }}
</style></head><body>
<canvas id="c"></canvas>
<div id="ui">
  <div class="badge">🛣️ {street_name.upper()}</div>
  <div class="badge badge-g" id="mbadge">{'🔄 TRANSFORMATION' if mode=='transform' else '🎮 LIVE ANIMATION'}</div>
</div>
<div id="stats">Vehicles: <span id="sv">0</span> &nbsp; Pedestrians: <span id="sp">0</span> &nbsp; Cyclists: <span id="sc">0</span></div>
{transform_bar}
<script>
{_DRAW_ENGINE}

const canvas = document.getElementById('c');
const ctx    = canvas.getContext('2d');
function resize() {{ canvas.width=window.innerWidth; canvas.height={height_px}; }}
resize(); window.addEventListener('resize', resize);

const INIT = {{
  roadW:{road_width}, fp:{footpath_width}, cy:{cycle_width}, gr:{green_width},
  lanes:{num_lanes}, sm:{sm}, showPed:{show_ped}, showCyc:{show_cyc}, mode:"{mode}",
}};

let transP = 0;
{'const sl=document.getElementById("tslider"); const pctEl=document.getElementById("tpct"); sl.addEventListener("input",()=>{{ transP=sl.value/100; pctEl.textContent=sl.value+"%"; }});' if mode=='transform' else ''}

function getLayout() {{
  if (INIT.mode === 'transform') {{
    const fp = lerp(INIT.fp, 2.5, transP);
    const cy = lerp(0.0, 2.0, transP);
    const gr = lerp(0.0, 2.0, transP);
    const lanes = Math.round(lerp(INIT.lanes, Math.max(2, INIT.lanes-1), transP));
    return makeLayout(fp, cy, gr, lanes, INIT.roadW);
  }}
  return makeLayout(INIT.fp, INIT.cy, INIT.gr, INIT.lanes, INIT.roadW);
}}

let layout = getLayout();
let ents   = makeEntities(layout, 0, {height_px}, INIT.sm);
let lastLayout = JSON.stringify(layout);
let t = 0;

function loop(ts) {{
  t = ts / 1000;
  const H = {height_px};
  const W = canvas.width;

  const newLayout = getLayout();
  if (JSON.stringify(newLayout) !== lastLayout) {{
    lastLayout = JSON.stringify(newLayout);
    layout = newLayout;
    if (!INIT.showPed) ents.peds = [];
    if (!INIT.showCyc) ents.cyclists = [];
  }}

  ctx.clearRect(0, 0, W, H);
  drawScene(ctx, layout, t, 0, 0, W, H, ents, null, null);

  document.getElementById('sv').textContent = ents.vehicles.length;
  document.getElementById('sp').textContent = ents.peds.length;
  document.getElementById('sc').textContent = ents.cyclists.length;
  requestAnimationFrame(loop);
}}
requestAnimationFrame(loop);
</script></body></html>"""


def build_compare_html(
    road_width=14.0,
    fp_before=1.2, cy_before=0.0, gr_before=0.0, lanes_before=4, speed_before=60.0,
    fp_after=2.5,  cy_after=2.0,  gr_after=2.0,  lanes_after=3,  speed_after=35.0,
    street_name="Street",
    height_px=480,
    danger_before=7.0, danger_after=2.8,
    access_before=42.0, access_after=88.0,
    sustain_before=38.0, sustain_after=74.0,
    walk_before=45.0, walk_after=82.0,
) -> str:
    """
    Side-by-side comparison: left panel = existing (before), right panel = optimised (after).
    Both panels have fully animated vehicles, pedestrians, cyclists.
    """

    sm_b = speed_before / 50.0
    sm_a = speed_after  / 50.0

    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<style>
* {{ margin:0;padding:0;box-sizing:border-box; }}
body {{ background:#060b18;font-family:'Space Grotesk',sans-serif;overflow:hidden; }}
canvas {{ display:block; }}
#ui {{
  position:absolute;top:0;left:0;right:0;
  display:grid;grid-template-columns:1fr 4px 1fr;
  pointer-events:none;
}}
.panel-label {{
  padding:10px 0 0 0;
  text-align:center;
  font-size:13px;font-weight:800;letter-spacing:1.5px;
}}
.divider {{ background:rgba(255,255,255,0.15);width:4px; }}
#metrics {{
  position:absolute;bottom:0;left:0;right:0;
  display:grid;grid-template-columns:1fr 1fr 1fr 1fr;
  gap:8px;padding:8px 12px;
  background:rgba(6,11,24,0.92);
  border-top:1px solid rgba(255,255,255,0.08);
  height:{min(80, height_px//6)}px;
}}
.met {{ text-align:center;display:flex;flex-direction:column;justify-content:center; }}
.met-label {{ font-size:9px;color:#64748b;font-weight:700;letter-spacing:1px; }}
.met-vals {{ display:flex;justify-content:center;align-items:center;gap:6px;margin-top:2px; }}
.mv-b {{ font-size:13px;font-weight:800;color:#ff3b5c; }}
.mv-a {{ font-size:13px;font-weight:800;color:#00ff88; }}
.arr {{ color:#475569;font-size:12px; }}
#divline {{
  position:absolute;left:50%;top:0;bottom:{min(80,height_px//6)}px;
  width:3px;background:rgba(255,255,255,0.18);transform:translateX(-50%);
}}
</style></head><body>
<canvas id="c"></canvas>
<div id="ui">
  <div class="panel-label" style="color:#ff3b5c;">⚠️ EXISTING CONDITIONS</div>
  <div class="divider"></div>
  <div class="panel-label" style="color:#00ff88;">✨ IRC:103 OPTIMISED</div>
</div>
<div id="divline"></div>
<div id="metrics">
  <div class="met">
    <div class="met-label">DANGER SCORE</div>
    <div class="met-vals">
      <span class="mv-b">{danger_before:.1f}</span>
      <span class="arr">→</span>
      <span class="mv-a">{danger_after:.1f}</span>
    </div>
  </div>
  <div class="met">
    <div class="met-label">ACCESSIBILITY</div>
    <div class="met-vals">
      <span class="mv-b">{access_before:.0f}</span>
      <span class="arr">→</span>
      <span class="mv-a" style="color:#00d4ff;">{access_after:.0f}</span>
    </div>
  </div>
  <div class="met">
    <div class="met-label">SUSTAINABILITY</div>
    <div class="met-vals">
      <span class="mv-b">{sustain_before:.0f}</span>
      <span class="arr">→</span>
      <span class="mv-a">{sustain_after:.0f}</span>
    </div>
  </div>
  <div class="met">
    <div class="met-label">WALKABILITY</div>
    <div class="met-vals">
      <span class="mv-b">{walk_before:.0f}</span>
      <span class="arr">→</span>
      <span class="mv-a" style="color:#a78bfa;">{walk_after:.0f}</span>
    </div>
  </div>
</div>
<script>
{_DRAW_ENGINE}

const canvas = document.getElementById('c');
const ctx    = canvas.getContext('2d');
const METRICS_H = {min(80, height_px//6)};
const SCENE_H   = {height_px} - METRICS_H;

function resize() {{
  canvas.width  = window.innerWidth;
  canvas.height = {height_px};
}}
resize(); window.addEventListener('resize', resize);

const LB = makeLayout({fp_before}, {cy_before}, {gr_before}, {lanes_before}, {road_width});
const LA = makeLayout({fp_after},  {cy_after},  {gr_after},  {lanes_after},  {road_width});

let entsB = null;
let entsA = null;
let t = 0;

function loop(ts) {{
  t = ts / 1000;
  const W  = canvas.width;
  const hw = (W - 4) / 2;   // half-width minus divider

  // Lazy-init entities (need canvas size)
  if (!entsB) entsB = makeEntities(LB, 0, SCENE_H, {sm_b});
  if (!entsA) entsA = makeEntities(LA, 0, SCENE_H, {sm_a});

  ctx.clearRect(0, 0, W, {height_px});

  // Left panel — BEFORE
  ctx.save();
  ctx.beginPath();
  ctx.rect(0, 0, hw, SCENE_H);
  ctx.clip();
  drawScene(ctx, LB, t, 0, 0, hw, SCENE_H, entsB, null, null);
  ctx.restore();

  // Right panel — AFTER
  ctx.save();
  ctx.beginPath();
  ctx.rect(hw+4, 0, hw, SCENE_H);
  ctx.clip();
  drawScene(ctx, LA, t, hw+4, 0, hw, SCENE_H, entsA, null, null);
  ctx.restore();

  // Divider line on canvas
  ctx.fillStyle = 'rgba(255,255,255,0.18)';
  ctx.fillRect(hw, 0, 4, SCENE_H);

  requestAnimationFrame(loop);
}}
requestAnimationFrame(loop);
</script></body></html>"""
