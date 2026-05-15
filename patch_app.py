import re

new_section = '''
elif "Street Vision" in page:
    from utils.street_vision_ai import REDESIGN_FEATURES, STYLE_PRESETS, build_redesign_prompt, generate_redesign, analyze_uploaded_image, estimate_street_dimensions, compute_redesign_metrics, img_bytes_to_b64_uri, resize_image_bytes, enhance_output_image, get_pipeline_diagram_html
    from utils.budget_estimator import estimate_project_budget, format_inr, get_budget_pie_data

    st.markdown("<h3>🎨 STREET VISION AI — <span style=\'color:#00d4ff\'>NEXT-GEN</span> URBAN REDESIGN SYSTEM</h3>", unsafe_allow_html=True)

    # Sidebar config
    with st.sidebar:
        with st.expander("🔑 API KEYS", expanded=True):
            hf_token = st.text_input("HuggingFace Token", type="password", help="Free at huggingface.co")
            mapillary_token = st.text_input("Mapillary Token (optional)", type="password")
        with st.expander("📍 PROJECT CONFIG"):
            city_sel   = st.selectbox("City", list(STYLE_PRESETS.keys().__class__(["Bangalore","Delhi","Mumbai","Hyderabad","Tier-2 City"])), index=0)
            style_sel  = st.selectbox("Design Style", list(STYLE_PRESETS.keys()), index=3)
            road_len   = st.slider("Street Length (m)", 50, 500, 100)

    # Pipeline diagram
    components.html(get_pipeline_diagram_html(), height=120, scrolling=False)

    # Upload + Feature Selection
    up_col, feat_col = st.columns([4, 6])

    with up_col:
        st.markdown("<div class=\'metric-label\' style=\'margin-bottom:8px;\'>📸 UPLOAD STREET IMAGE</div>", unsafe_allow_html=True)
        uploaded = st.file_uploader("Upload JPG/PNG street photo", type=["jpg","jpeg","png"], label_visibility="collapsed")
        if uploaded:
            raw_bytes = uploaded.read()
            st.image(raw_bytes, use_container_width=True, caption="Original Street")
            analysis  = analyze_uploaded_image(raw_bytes)
            dims      = estimate_street_dimensions(analysis)
            st.markdown(f"""
            <div class="glass-card" style="padding:12px;margin-top:10px;">
            <div class="metric-label" style="margin-bottom:8px;">📏 AI DIMENSION ANALYSIS</div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:0.8rem;">
              <div><span style="color:#64748b;">Road Width</span><br><span class="mono" style="color:#00d4ff;">{dims["road_width_m"]} m</span></div>
              <div><span style="color:#64748b;">Sidewalk</span><br><span class="mono" style="color:#00ff88;">{dims["sidewalk_width_m"]} m</span></div>
              <div><span style="color:#64748b;">Green Cover</span><br><span class="mono" style="color:#22c55e;">{analysis["green_coverage_pct"]}%</span></div>
              <div><span style="color:#64748b;">Road Area</span><br><span class="mono" style="color:#f59e0b;">{dims["total_area_m2"]:.0f} m²</span></div>
            </div></div>""", unsafe_allow_html=True)
        else:
            st.info("Upload a real street photo to begin AI redesign.")
            analysis = {"green_coverage_pct":5.0,"road_coverage_pct":40.0,"brightness_pct":50.0,"is_daytime":True}
            dims = {"road_width_m":14.0,"sidewalk_width_m":1.5,"green_area_pct":5.0,"total_area_m2":1400.0}
            raw_bytes = None

    with feat_col:
        st.markdown("<div class=\'metric-label\' style=\'margin-bottom:8px;\'>🎛️ REDESIGN FEATURES</div>", unsafe_allow_html=True)
        groups = {}
        for k, v in REDESIGN_FEATURES.items():
            groups.setdefault(v["group"], []).append(k)

        selected_features = []
        gcols = st.columns(2)
        gi = 0
        for grp, flist in groups.items():
            with gcols[gi % 2]:
                st.markdown(f"<div style=\'font-size:0.7rem;color:#64748b;text-transform:uppercase;letter-spacing:1px;margin-bottom:4px;\'>{grp}</div>", unsafe_allow_html=True)
                for feat in flist:
                    meta = REDESIGN_FEATURES[feat]
                    if st.checkbox(f"{meta[\'icon\']} {feat}", key=f"feat_{feat}"):
                        selected_features.append(feat)
            gi += 1

    st.markdown("<hr style=\'border-color:rgba(255,255,255,0.07);margin:20px 0;\'>", unsafe_allow_html=True)

    if st.button("🚀 GENERATE AI REDESIGN", type="primary", use_container_width=True):
        if not selected_features:
            st.warning("Select at least one redesign feature.")
        else:
            with st.spinner("Running AI pipeline..."):
                prompts = build_redesign_prompt(selected_features, city_sel if "city_sel" in dir() else "Bangalore", style_sel if "style_sel" in dir() else "🤖 Smart City 2030", analysis)
                resized = resize_image_bytes(raw_bytes) if raw_bytes else None
                out_bytes, src_label = generate_redesign(resized, prompts, hf_token if hf_token else "")
                if out_bytes:
                    out_bytes = enhance_output_image(out_bytes)
                metrics = compute_redesign_metrics(analysis, selected_features, dims)
                st.session_state["sv_out_bytes"]  = out_bytes
                st.session_state["sv_src_label"]  = src_label
                st.session_state["sv_metrics"]    = metrics
                st.session_state["sv_raw_bytes"]  = raw_bytes
                st.session_state["sv_prompts"]    = prompts
                st.session_state["sv_dims"]       = dims
                st.session_state["sv_features"]   = selected_features

    if "sv_out_bytes" in st.session_state:
        out_bytes = st.session_state["sv_out_bytes"]
        src_label = st.session_state["sv_src_label"]
        metrics   = st.session_state["sv_metrics"]
        raw_bytes2= st.session_state.get("sv_raw_bytes")
        prompts2  = st.session_state.get("sv_prompts", {})
        feats2    = st.session_state.get("sv_features", [])
        dims2     = st.session_state.get("sv_dims", dims)

        st.markdown("<div class=\'metric-label\' style=\'margin-bottom:12px;\'>BEFORE vs AFTER — AI REDESIGN</div>", unsafe_allow_html=True)

        if out_bytes and raw_bytes2:
            before_uri = img_bytes_to_b64_uri(raw_bytes2)
            after_uri  = img_bytes_to_b64_uri(out_bytes)
            slider_html = f"""
            <style>
            .compare-wrap{{position:relative;width:100%;max-width:900px;margin:auto;border-radius:14px;overflow:hidden;box-shadow:0 0 40px rgba(0,212,255,0.3);}}
            .compare-wrap img{{width:100%;height:420px;object-fit:cover;display:block;}}
            .compare-after{{position:absolute;top:0;left:0;width:50%;overflow:hidden;height:100%;}}
            .compare-after img{{width:200%;max-width:none;}}
            .slider-ctrl{{position:absolute;top:0;left:50%;transform:translateX(-50%);width:4px;height:100%;background:#00d4ff;cursor:ew-resize;}}
            .slider-ctrl::before{{content:"◀ ▶";position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);color:#00d4ff;font-size:1rem;white-space:nowrap;background:rgba(0,0,0,0.8);padding:4px 8px;border-radius:8px;border:1px solid #00d4ff;}}
            </style>
            <div class="compare-wrap" id="cw" style="user-select:none;">
              <img src="{after_uri}" alt="After"/>
              <div class="compare-after" id="ca"><img src="{before_uri}" alt="Before" style="height:420px;"/></div>
              <div class="slider-ctrl" id="sl"></div>
            </div>
            <script>
            (function(){{
              var cw=document.getElementById("cw"),ca=document.getElementById("ca"),sl=document.getElementById("sl");
              var drag=false;
              function setPct(e){{
                var r=cw.getBoundingClientRect();
                var x=Math.max(0,Math.min(1,(e.clientX-r.left)/r.width));
                ca.style.width=(x*100)+"%"; sl.style.left=(x*100)+"%";
              }}
              sl.addEventListener("mousedown",function(){{drag=true;}});
              document.addEventListener("mouseup",function(){{drag=false;}});
              document.addEventListener("mousemove",function(e){{if(drag)setPct(e);}});
              sl.addEventListener("touchstart",function(){{drag=true;}},{{passive:true}});
              document.addEventListener("touchend",function(){{drag=false;}});
              document.addEventListener("touchmove",function(e){{if(drag)setPct(e.touches[0]);}},{{passive:true}});
            }})();
            </script>
            <div style="display:flex;justify-content:space-between;margin-top:6px;">
              <span style="font-size:0.7rem;color:#ff3b5c;background:rgba(255,59,92,0.1);padding:2px 8px;border-radius:4px;">◀ BEFORE</span>
              <span style="font-size:0.7rem;color:#64748b;">← Drag slider →</span>
              <span style="font-size:0.7rem;color:#00ff88;background:rgba(0,255,136,0.1);padding:2px 8px;border-radius:4px;">AFTER ▶</span>
            </div>"""
            components.html(slider_html, height=460, scrolling=False)
        elif out_bytes:
            st.image(out_bytes, caption=f"AI Redesign [{src_label}]", use_container_width=True)
        else:
            st.warning(f"AI generation unavailable [{src_label}]. Check HuggingFace token or try again.")

        src_color = {"INSTRUCT-PIX2PIX":"#00ff88","STABLE DIFFUSION":"#00d4ff"}.get(src_label,"#f59e0b")
        st.markdown(f"<div style=\'text-align:center;margin:8px 0;\'><span style=\'font-size:0.7rem;background:rgba(0,0,0,0.5);padding:3px 10px;border-radius:20px;color:{src_color};border:1px solid {src_color}44;\'>🧠 ENGINE: {src_label}</span></div>", unsafe_allow_html=True)

        # Prompt used
        with st.expander("🔬 AI PROMPT USED"):
            st.code(prompts2.get("instruction_prompt","") or prompts2.get("main_prompt",""), language="")

        st.markdown("<hr style=\'border-color:rgba(255,255,255,0.07);margin:20px 0;\'>", unsafe_allow_html=True)

        # Metrics row
        st.markdown("<div class=\'metric-label\' style=\'margin-bottom:12px;\'>📊 PROJECTED IMPACT METRICS</div>", unsafe_allow_html=True)
        m1,m2,m3,m4,m5,m6 = st.columns(6)
        m1.markdown(f\'<div class="glass-card" style="padding:12px;text-align:center"><div class="metric-label">WALKABILITY</div><div class="metric-value metric-blue" style="font-size:2rem;">{metrics["walkability_score"]}</div></div>\', unsafe_allow_html=True)
        m2.markdown(f\'<div class="glass-card" style="padding:12px;text-align:center"><div class="metric-label">SUSTAINABILITY</div><div class="metric-value metric-green" style="font-size:2rem;">{metrics["sustainability_score"]}</div></div>\', unsafe_allow_html=True)
        m3.markdown(f\'<div class="glass-card" style="padding:12px;text-align:center"><div class="metric-label">GREEN COVER</div><div class="metric-value metric-green" style="font-size:2rem;">{metrics["after_green_pct"]}%</div></div>\', unsafe_allow_html=True)
        m4.markdown(f\'<div class="glass-card" style="padding:12px;text-align:center"><div class="metric-label">CO₂/DAY</div><div class="metric-value" style="color:#f59e0b;font-size:2rem;">-{metrics["co2_saved_day_kg"]}kg</div></div>\', unsafe_allow_html=True)
        m5.markdown(f\'<div class="glass-card" style="padding:12px;text-align:center"><div class="metric-label">TREES ADDED</div><div class="metric-value" style="color:#22c55e;font-size:2rem;">+{metrics["trees_added"]}</div></div>\', unsafe_allow_html=True)
        m6.markdown(f\'<div class="glass-card" style="padding:12px;text-align:center"><div class="metric-label">URBAN DNA</div><div class="metric-value" style="color:#7c3aed;font-size:2rem;">{int(metrics["urban_dna_after"])}</div></div>\', unsafe_allow_html=True)

        # Budget Estimator
        st.markdown("<hr style=\'border-color:rgba(255,255,255,0.07);margin:20px 0;\'>", unsafe_allow_html=True)
        st.markdown("<div class=\'metric-label\' style=\'margin-bottom:12px;\'>💰 URBAN BUDGET ESTIMATOR</div>", unsafe_allow_html=True)

        city_for_budget = st.session_state.get("_city_sel","Bangalore")
        budget = estimate_project_budget(feats2, road_length_m=road_len if "road_len" in dir() else 100, total_road_area_m2=dims2.get("total_area_m2",1400), city=city_for_budget)
        labels, values, colors = get_budget_pie_data(budget)

        bc1, bc2 = st.columns([5,5])
        with bc1:
            st.markdown(f"""
            <div class="glass-card">
            <div class="metric-label" style="margin-bottom:12px;">COST BREAKDOWN — {budget["city"]}</div>
            <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid rgba(255,255,255,0.05);">
              <span style="color:#94a3b8;">Material Cost</span><span class="mono" style="color:#00d4ff;">{format_inr(budget["material_inr"])}</span></div>
            <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid rgba(255,255,255,0.05);">
              <span style="color:#94a3b8;">Labor Cost</span><span class="mono" style="color:#7c3aed;">{format_inr(budget["labor_inr"])}</span></div>
            <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid rgba(255,255,255,0.05);">
              <span style="color:#94a3b8;">Smart Infrastructure</span><span class="mono" style="color:#f59e0b;">{format_inr(budget["smart_infra_inr"])}</span></div>
            <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid rgba(255,255,255,0.05);">
              <span style="color:#94a3b8;">Greenery</span><span class="mono" style="color:#22c55e;">{format_inr(budget["greenery_inr"])}</span></div>
            <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid rgba(255,255,255,0.05);">
              <span style="color:#94a3b8;">Contingency (10%)</span><span class="mono" style="color:#94a3b8;">{format_inr(budget["contingency_inr"])}</span></div>
            <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid rgba(255,255,255,0.05);">
              <span style="color:#94a3b8;">GST (18%)</span><span class="mono" style="color:#94a3b8;">{format_inr(budget["gst_inr"])}</span></div>
            <div style="display:flex;justify-content:space-between;padding:10px 0;margin-top:8px;border-top:2px solid rgba(0,212,255,0.3);">
              <span style="color:#f0f9ff;font-weight:700;font-family:\'Space Grotesk\',sans-serif;">TOTAL PROJECT COST</span>
              <span class="mono" style="color:#00d4ff;font-size:1.3rem;font-weight:700;">{format_inr(budget["grand_total_inr"])}</span></div>
            <div style="display:flex;justify-content:space-between;padding:6px 0;">
              <span style="color:#64748b;font-size:0.75rem;">Annual Maintenance Est.</span>
              <span class="mono" style="color:#64748b;font-size:0.75rem;">{format_inr(budget["maintenance_annual_inr"])}/yr</span></div>
            </div>""", unsafe_allow_html=True)

        with bc2:
            fig_pie = go.Figure(go.Pie(
                labels=labels, values=values, hole=0.55,
                marker=dict(colors=colors, line=dict(color="#030712", width=2)),
                textinfo="label+percent", textfont=dict(family="Space Grotesk", size=11, color="#f0f9ff"),
                hovertemplate="%{label}: ₹%{value:,.0f}<extra></extra>"))
            fig_pie.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Space Grotesk", color="#94a3b8"),
                showlegend=False, height=320, margin=dict(t=10,b=10,l=10,r=10),
                annotations=[dict(text=f"{format_inr(budget[\'grand_total_inr\'])}", x=0.5, y=0.5,
                                  font=dict(size=13,color="#00d4ff",family="Space Grotesk"), showarrow=False)])
            st.plotly_chart(fig_pie, use_container_width=True)

        # Line items table
        if budget["line_items"]:
            with st.expander("📋 DETAILED LINE ITEMS"):
                cat_colors = {"Material":"#00d4ff","Greenery":"#22c55e","Smart Infra":"#f59e0b"}
                tbl = "<div class=\'glass-card\' style=\'padding:0;overflow:hidden;\'><table style=\'width:100%;border-collapse:collapse;font-size:0.82rem;\'>"
                tbl += "<tr style=\'border-bottom:1px solid rgba(255,255,255,0.1);\'><th style=\'padding:10px 14px;color:#64748b;text-align:left;\'>Item</th><th style=\'padding:10px;color:#64748b;\'>Qty</th><th style=\'padding:10px;color:#64748b;\'>Unit ₹</th><th style=\'padding:10px;color:#64748b;text-align:right;\'>Total</th></tr>"
                for itm in budget["line_items"]:
                    c = cat_colors.get(itm["category"],"#94a3b8")
                    tbl += f"<tr style=\'border-bottom:1px solid rgba(255,255,255,0.04);\'><td style=\'padding:9px 14px;color:#e2e8f0;\'>{itm[\'item\']}<br><span style=\'font-size:0.68rem;color:{c};\'>{itm[\'category\']}</span></td><td style=\'padding:9px;color:#94a3b8;text-align:center;\'>{itm[\'qty\']}</td><td style=\'padding:9px;color:#94a3b8;text-align:center;\'>₹{itm[\'unit_cost\']:,}</td><td class=\'mono\' style=\'padding:9px 14px;color:{c};text-align:right;font-weight:600;\'>{format_inr(itm[\'cost_inr\'])}</td></tr>"
                tbl += "</table></div>"
                st.markdown(tbl, unsafe_allow_html=True)
'''

with open("app.py", "r", encoding="utf-8") as f:
    content = f.read()

# Find the old Street Vision section
start_marker = '    st.markdown("<h3>STREET VISION:'
if start_marker not in content:
    start_marker = '    st.markdown("""<h3>STREET VISION:'
if start_marker not in content:
    # try old format
    start_marker = "    st.markdown(\"<h3>STREET VISION:"

# Find between "elif "Street Vision" in page:" and the next top-level "elif" or "# ══"
import re
pattern = r'(elif "Street Vision" in page:)(.*?)(# ════.*?MODULE 4b)'
m = re.search(pattern, content, re.DOTALL)
if m:
    new_content = content[:m.start()] + new_section + "\n\n\n" + content[m.start(3):]
    with open("app.py", "w", encoding="utf-8") as f:
        f.write(new_content)
    print("SUCCESS: Street Vision section replaced.")
else:
    print("PATTERN NOT FOUND — dumping search context:")
    idx = content.find('elif "Street Vision" in page:')
    print(repr(content[idx:idx+200]))
