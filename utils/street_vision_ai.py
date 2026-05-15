"""
PedSafe AI — Next-Gen Street Vision AI Engine
AI Urban Redesign Pipeline using Replicate API (SDXL + Realistic Vision).
Photorealistic smart-city street transformation system.
"""
import io, os, base64, random, time, traceback
from PIL import Image, ImageFilter, ImageEnhance, ImageStat

# ── Replicate Configuration ──────────────────────────────────────────────────────
REPLICATE_SDXL_MODEL     = "stability-ai/sdxl:7762fd07cf82c948538e41f63f77d685e02b063e37e496e96eefd46c929f9bdc"
REPLICATE_IMG2IMG_MODEL  = "stability-ai/sdxl:7762fd07cf82c948538e41f63f77d685e02b063e37e496e96eefd46c929f9bdc"
REPLICATE_REALISTIC_MODEL= "lucataco/realistic-vision-v5.1:2c3e25b0f4ae215032ef0c4af0020e1a34ce41d13d0e4020da74d55bf59e407b"

# ── Redesign Feature Catalogue ───────────────────────────────────────────────────
REDESIGN_FEATURES = {
    "Smart Sidewalks":      {"group":"Pedestrian",  "icon":"🚶","color":"#00ff88","prompt":"wide smart sidewalks with textured paving and embedded LED guide strips"},
    "Tactile Paving":       {"group":"Pedestrian",  "icon":"👁", "color":"#00d4ff","prompt":"tactile paving guide strips for visually impaired pedestrians"},
    "Public Seating":       {"group":"Pedestrian",  "icon":"🪑","color":"#7c3aed","prompt":"modern ergonomic public benches and rest areas along the sidewalk"},
    "Universal Ramps":      {"group":"Pedestrian",  "icon":"♿","color":"#f59e0b","prompt":"smooth universal accessibility ramps at all crossings"},
    "Green Corridors":      {"group":"Green",       "icon":"🌿","color":"#00ff88","prompt":"lush green landscaped corridor with native tropical plants"},
    "Trees & Landscaping":  {"group":"Green",       "icon":"🌳","color":"#22c55e","prompt":"tall native Indian trees providing full canopy shade along the boulevard"},
    "Rain Gardens":         {"group":"Green",       "icon":"💧","color":"#00d4ff","prompt":"bioswale rain gardens with native wetland plants for stormwater management"},
    "Drainage Upgrades":    {"group":"Green",       "icon":"🌊","color":"#3b82f6","prompt":"modern covered drainage channels with permeable pavement"},
    "Smart Lighting":       {"group":"Smart City",  "icon":"💡","color":"#f59e0b","prompt":"modern solar-powered adaptive LED street lighting with CCTV integration"},
    "EV Charging Stations": {"group":"Smart City",  "icon":"⚡","color":"#00d4ff","prompt":"sleek EV charging kiosks with solar canopy"},
    "Smart Traffic Signals":{"group":"Smart City",  "icon":"🚦","color":"#ff3b5c","prompt":"AI-powered smart traffic signals with pedestrian countdown timers"},
    "IoT Sensors":          {"group":"Smart City",  "icon":"📡","color":"#7c3aed","prompt":"discrete IoT environmental monitoring sensors embedded in infrastructure"},
    "Bike Lanes":           {"group":"Traffic",     "icon":"🚲","color":"#00ff88","prompt":"protected cycling lane with green markings and physical separation bollards"},
    "Road Markings":        {"group":"Traffic",     "icon":"🛣","color":"#00d4ff","prompt":"bright thermoplastic road markings with LED-embedded crosswalks"},
    "Parking Optimization": {"group":"Traffic",     "icon":"🅿","color":"#94a3b8","prompt":"organized smart parking bays with sensor-enabled guidance"},
    "Traffic Calming":      {"group":"Traffic",     "icon":"🐢","color":"#f59e0b","prompt":"traffic calming features: speed tables, chicanes, raised pedestrian crossings"},
}

STYLE_PRESETS = {
    "🌆 Modern Minimal":  "ultra-clean modern urban design, minimalist architecture, concrete and glass, sharp lines",
    "🌿 Green Corridor":  "lush tropical green boulevard, dense canopy, biophilic design, sustainable urban forest",
    "🏛 Heritage Blend":  "heritage-sensitive redesign blending traditional Indian architecture with modern infrastructure",
    "🤖 Smart City 2030": "futuristic smart city aesthetic, technology-forward, glowing accents, connected infrastructure",
    "🌱 Eco Urban":       "eco-friendly sustainable urban design, solar panels, vertical gardens, recycled materials",
    "🚀 Futuristic":      "futuristic cyberpunk-meets-green city, holographic signage, autonomous vehicles, living walls",
    "🏗 Indian Modern":   "contemporary Indian urban design, vibrant culture meets modern infrastructure, terracotta and glass",
}

CITY_STYLES = {
    "Bangalore":   "Bengaluru India urban street, South Indian metropolitan, tropical climate",
    "Delhi":       "New Delhi India wide boulevard, North Indian metropolitan",
    "Mumbai":      "Mumbai India coastal city street, high density urban",
    "Hyderabad":   "Hyderabad India smart city street, modern infrastructure",
    "Tier-2 City": "Indian Tier-2 city street, mixed traditional and modern",
}

# ── Pipeline Step Labels ─────────────────────────────────────────────────────────
PIPELINE_STEPS = [
    ("📸", "Upload", "#00d4ff"),
    ("🔍", "Analysis", "#7c3aed"),
    ("🧠", "Prompt Build", "#f59e0b"),
    ("⚡", "Replicate API", "#00ff88"),
    ("🎨", "SDXL Render", "#00d4ff"),
    ("✨", "Post-Process", "#7c3aed"),
    ("📊", "Metrics", "#00ff88"),
]


# ── Image Analysis ───────────────────────────────────────────────────────────────
def analyze_uploaded_image(img_bytes: bytes) -> dict:
    try:
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        w, h = img.size
        stat = ImageStat.Stat(img)
        r_m, g_m, b_m = stat.mean[:3]
        brightness = (r_m * 0.299 + g_m * 0.587 + b_m * 0.114) / 255 * 100
        import numpy as np
        arr = np.array(img)
        green_mask = (arr[:,:,1] > arr[:,:,0]*1.15) & (arr[:,:,1] > arr[:,:,2]*1.15) & (arr[:,:,1] > 60)
        green_pct  = float(green_mask.sum()) / (w * h) * 100
        bot = arr[int(h*0.5):,:,:]
        grey_mask  = (abs(bot[:,:,0].astype(int)-bot[:,:,1].astype(int))<20) & \
                     (abs(bot[:,:,1].astype(int)-bot[:,:,2].astype(int))<20) & \
                     (bot[:,:,0]>30) & (bot[:,:,0]<160)
        road_pct = float(grey_mask.sum()) / (int(h*0.5)*w) * 100
        return {"width":w,"height":h,"brightness_pct":round(brightness,1),
                "green_coverage_pct":round(min(green_pct,60),1),
                "road_coverage_pct":round(min(road_pct,90),1),
                "is_daytime":brightness>35,"has_vegetation":green_pct>5}
    except Exception as e:
        print(f"[Analysis] {e}")
        return {"width":800,"height":600,"green_coverage_pct":5.0,
                "road_coverage_pct":40.0,"brightness_pct":50.0,"is_daytime":True,"has_vegetation":False}


def estimate_street_dimensions(analysis: dict, road_width_hint: float = 14.0) -> dict:
    road_pct = analysis.get("road_coverage_pct", 40.0)
    est_road = round(max(6.0, min(30.0, road_width_hint*(road_pct/45.0))),1)
    est_sw   = round(max(0.5, est_road*0.12),1)
    est_green= round(analysis.get("green_coverage_pct",5)*0.8,1)
    return {"road_width_m":est_road,"sidewalk_width_m":est_sw,
            "green_area_pct":est_green,"building_spacing_m":round(est_road+est_sw*2+2,1),
            "parking_area_m2":round(est_road*0.15*50,0),"total_area_m2":round(est_road*100,0)}


# ── Prompt Builder ───────────────────────────────────────────────────────────────
def build_redesign_prompt(selected_features, city="Bangalore", style_preset="🤖 Smart City 2030", analysis=None):
    city_ctx   = CITY_STYLES.get(city, CITY_STYLES["Bangalore"])
    style_desc = STYLE_PRESETS.get(style_preset, STYLE_PRESETS["🤖 Smart City 2030"])
    feat_prompts = [REDESIGN_FEATURES[f]["prompt"] for f in selected_features if f in REDESIGN_FEATURES]
    if not feat_prompts:
        feat_prompts = ["wide smart sidewalks","tall native trees","modern LED street lighting","protected cycling lane"]
    feat_str = ", ".join(feat_prompts)
    lighting = "golden hour warm lighting" if (analysis and analysis.get("is_daytime")) else "bright daylight"

    main = (f"Highly realistic photorealistic architectural render of a redesigned {city_ctx}. "
            f"{style_desc}. Street-level perspective showing: {feat_str}. "
            f"Organised traffic, clean modern urban environment, {lighting}, "
            f"8K resolution, professional urban planning render, realistic materials, sharp focus, "
            f"award-winning architectural visualization, drone perspective, masterplan quality.")

    neg  = ("cartoon, illustration, anime, low quality, blurry, ugly, distorted, "
            "unrealistic, sketch, painting, watercolor, grainy, noisy, text, watermark, deformed, "
            "oversaturated, disfigured, bad anatomy, childish, clipart, 3d render, video game")

    instr= (f"Transform this street into a sustainable smart city: add "
            f"{', '.join(feat_prompts[:4])}. Photorealistic urban planning render.")

    return {"main_prompt":main,"negative_prompt":neg,"instruction_prompt":instr,"features_count":len(selected_features)}


# ── Replicate AI Generation ──────────────────────────────────────────────────────
def _ensure_replicate_token(api_token: str):
    """Set the Replicate API token in environment."""
    if api_token:
        os.environ["REPLICATE_API_TOKEN"] = api_token


def _image_to_data_uri(img_bytes: bytes) -> str:
    """Convert image bytes to a data URI for Replicate input."""
    b64 = base64.b64encode(img_bytes).decode("utf-8")
    return f"data:application/octet-stream;base64,{b64}"


def generate_redesign_replicate_img2img(img_bytes: bytes, prompts: dict, api_token: str, progress_cb=None):
    """
    Image-to-image generation using Replicate SDXL img2img.
    Takes an input street photo and transforms it.
    """
    try:
        import replicate
        _ensure_replicate_token(api_token)

        if progress_cb:
            progress_cb("Preparing image for AI pipeline...", 0.2)

        # Resize for optimal SDXL processing
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        img.thumbnail((1024, 1024), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)

        image_uri = _image_to_data_uri(buf.getvalue())

        if progress_cb:
            progress_cb("Sending to Replicate SDXL engine...", 0.4)

        output = replicate.run(
            REPLICATE_SDXL_MODEL,
            input={
                "prompt": prompts["main_prompt"],
                "negative_prompt": prompts["negative_prompt"],
                "image": image_uri,
                "num_inference_steps": 35,
                "guidance_scale": 7.5,
                "prompt_strength": 0.65,
                "width": 1024,
                "height": 768,
                "scheduler": "K_EULER",
                "refine": "expert_ensemble_refiner",
                "high_noise_frac": 0.8,
                "num_outputs": 1,
            }
        )

        if progress_cb:
            progress_cb("Downloading generated image...", 0.8)

        # Replicate returns a list of URLs or FileOutput objects
        if output:
            result = output[0] if isinstance(output, list) else output
            # Handle FileOutput object (has .read() method) or URL string
            if hasattr(result, 'read'):
                return result.read(), "REPLICATE SDXL (IMG2IMG)"
            else:
                import httpx
                resp = httpx.get(str(result), timeout=60)
                resp.raise_for_status()
                return resp.content, "REPLICATE SDXL (IMG2IMG)"

        return None, "NO OUTPUT"

    except Exception as e:
        print(f"[Replicate img2img] {e}")
        traceback.print_exc()
        return None, f"IMG2IMG ERROR: {str(e)[:80]}"


def generate_redesign_replicate_txt2img(prompts: dict, api_token: str, progress_cb=None):
    """
    Text-to-image generation using Replicate SDXL.
    Creates a redesigned street from scratch based on prompt.
    """
    try:
        import replicate
        _ensure_replicate_token(api_token)

        if progress_cb:
            progress_cb("Building AI generation prompt...", 0.3)

        output = replicate.run(
            REPLICATE_SDXL_MODEL,
            input={
                "prompt": prompts["main_prompt"],
                "negative_prompt": prompts["negative_prompt"],
                "num_inference_steps": 40,
                "guidance_scale": 8.0,
                "width": 1024,
                "height": 768,
                "scheduler": "K_EULER",
                "refine": "expert_ensemble_refiner",
                "high_noise_frac": 0.8,
                "num_outputs": 1,
            }
        )

        if progress_cb:
            progress_cb("Downloading generated image...", 0.8)

        if output:
            result = output[0] if isinstance(output, list) else output
            if hasattr(result, 'read'):
                return result.read(), "REPLICATE SDXL (TXT2IMG)"
            else:
                import httpx
                resp = httpx.get(str(result), timeout=60)
                resp.raise_for_status()
                return resp.content, "REPLICATE SDXL (TXT2IMG)"

        return None, "NO OUTPUT"

    except Exception as e:
        print(f"[Replicate txt2img] {e}")
        traceback.print_exc()
        return None, f"TXT2IMG ERROR: {str(e)[:80]}"


def generate_redesign_realistic(img_bytes: bytes, prompts: dict, api_token: str, progress_cb=None):
    """
    Realistic Vision v5.1 model — alternative for highly photorealistic output.
    """
    try:
        import replicate
        _ensure_replicate_token(api_token)

        if progress_cb:
            progress_cb("Preparing for Realistic Vision model...", 0.2)

        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        img.thumbnail((768, 768), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)

        if progress_cb:
            progress_cb("Running Realistic Vision v5.1...", 0.4)

        output = replicate.run(
            REPLICATE_REALISTIC_MODEL,
            input={
                "prompt": prompts["main_prompt"],
                "negative_prompt": prompts["negative_prompt"],
                "image": _image_to_data_uri(buf.getvalue()),
                "num_inference_steps": 30,
                "guidance_scale": 7.0,
                "strength": 0.6,
                "width": 768,
                "height": 512,
                "num_outputs": 1,
            }
        )

        if progress_cb:
            progress_cb("Downloading result...", 0.8)

        if output:
            result = output[0] if isinstance(output, list) else output
            if hasattr(result, 'read'):
                return result.read(), "REALISTIC VISION V5.1"
            else:
                import httpx
                resp = httpx.get(str(result), timeout=60)
                resp.raise_for_status()
                return resp.content, "REALISTIC VISION V5.1"

        return None, "NO OUTPUT"

    except Exception as e:
        print(f"[Realistic Vision] {e}")
        traceback.print_exc()
        return None, f"REALISTIC ERROR: {str(e)[:80]}"


def generate_redesign_pollinations(prompts: dict, progress_cb=None):
    """
    Free AI image generation using Pollinations.ai — no API key required.
    Uses FLUX model for high-quality photorealistic output.
    """
    try:
        import requests, urllib.parse

        if progress_cb:
            progress_cb("Connecting to Pollinations AI (free engine)...", 0.3)

        prompt = prompts["main_prompt"]
        encoded = urllib.parse.quote(prompt)
        seed = random.randint(1, 999999)
        url = f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=768&nologo=true&seed={seed}&model=flux"

        if progress_cb:
            progress_cb("Generating photorealistic redesign (30-60s)...", 0.5)

        resp = requests.get(url, timeout=120)
        resp.raise_for_status()

        if resp.status_code == 200 and len(resp.content) > 1000:
            if progress_cb:
                progress_cb("Image received from Pollinations AI!", 0.9)
            return resp.content, "POLLINATIONS AI (FLUX)"

        return None, "POLLINATIONS NO OUTPUT"

    except Exception as e:
        print(f"[Pollinations] {e}")
        traceback.print_exc()
        return None, f"POLLINATIONS ERROR: {str(e)[:80]}"


def generate_redesign(img_bytes, prompts, api_token, model_choice="SDXL", progress_cb=None, max_retries=2):
    """
    Main generation entrypoint with retry logic, model selection, and free fallback.
    
    Pipeline: Replicate (paid) → Pollinations AI (free fallback)
    
    Args:
        img_bytes: Input image bytes (or None for txt2img)
        prompts: Prompt dict from build_redesign_prompt()
        api_token: Replicate API token
        model_choice: "SDXL", "Realistic Vision", or "Pollinations (Free)"
        progress_cb: Optional callback(message, progress_float) for UI updates
        max_retries: Number of retry attempts on failure
    """
    # Direct Pollinations mode (free, no token needed)
    if model_choice == "Pollinations (Free)":
        if progress_cb:
            progress_cb("Using Pollinations AI (free, no API key needed)...", 0.2)
        return generate_redesign_pollinations(prompts, progress_cb)

    # Try Replicate if token is available
    if api_token:
        for attempt in range(max_retries + 1):
            if attempt > 0:
                if progress_cb:
                    progress_cb(f"Retrying Replicate... (attempt {attempt+1}/{max_retries+1})", 0.1)
                time.sleep(2)

            # Try img2img first if we have an image
            if img_bytes:
                if model_choice == "Realistic Vision":
                    result, label = generate_redesign_realistic(img_bytes, prompts, api_token, progress_cb)
                else:
                    result, label = generate_redesign_replicate_img2img(img_bytes, prompts, api_token, progress_cb)
                if result:
                    return result, label

            # Fall back to txt2img
            result, label = generate_redesign_replicate_txt2img(prompts, api_token, progress_cb)
            if result:
                return result, label

    # Auto-fallback to Pollinations (free)
    if progress_cb:
        progress_cb("Replicate unavailable — switching to Pollinations AI (free)...", 0.2)
    print("[generate_redesign] Replicate failed or no token, falling back to Pollinations AI")
    return generate_redesign_pollinations(prompts, progress_cb)


# ── Post-processing & Metrics ────────────────────────────────────────────────────
def compute_redesign_metrics(before_analysis, selected_features, dimensions):
    has_trees   = any(f in selected_features for f in ["Trees & Landscaping","Green Corridors","Rain Gardens"])
    has_bike    = "Bike Lanes" in selected_features
    has_sw      = "Smart Sidewalks" in selected_features
    has_light   = "Smart Lighting" in selected_features
    has_sig     = "Smart Traffic Signals" in selected_features
    has_ev      = "EV Charging Stations" in selected_features
    n = len(selected_features)
    before_g = before_analysis.get("green_coverage_pct", 5.0)
    g_gain   = min(45.0, n*2.5 + (15 if has_trees else 0))
    after_g  = round(min(60, before_g+g_gain),1)
    walk_b   = 30 + before_g*0.5
    walk_g   = (20 if has_sw else 0)+(10 if has_sig else 0)+(8 if has_light else 0)+(5 if has_bike else 0)+n*2
    walkability  = round(min(98, walk_b+walk_g),0)
    sustain      = round(min(95, 40+n*3+(10 if has_trees else 0)+(8 if has_ev else 0)),0)
    danger_red   = round(min(6.0, n*0.35+(0.5 if has_sig else 0)+(0.3 if has_light else 0)),1)
    co2_day      = round(n*12+(50 if has_trees else 0)+(30 if has_bike else 0),0)
    co2_yr       = round(co2_day*365/1000,1)
    trees        = random.randint(8,20) if has_trees else 0
    return {"before_green_pct":before_g,"after_green_pct":after_g,"green_gain_pct":round(g_gain,1),
            "walkability_score":int(walkability),"sustainability_score":int(sustain),
            "danger_reduction":danger_red,"co2_saved_day_kg":int(co2_day),"co2_saved_year_t":co2_yr,
            "trees_added":trees,"features_applied":n,
            "urban_dna_before":round(walk_b*0.6,0),"urban_dna_after":round(min(95,(walk_b+walk_g)*0.6+n*2),0)}


def img_bytes_to_b64_uri(img_bytes, fmt="PNG"):
    b64 = base64.b64encode(img_bytes).decode("utf-8")
    mime = "image/png" if fmt.upper()=="PNG" else "image/jpeg"
    return f"data:{mime};base64,{b64}"


def resize_image_bytes(img_bytes, max_size=(1024,1024)):
    try:
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        img.thumbnail(max_size, Image.LANCZOS)
        buf = io.BytesIO(); img.save(buf,format="PNG"); return buf.getvalue()
    except Exception: return img_bytes


def enhance_output_image(img_bytes):
    try:
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        img = ImageEnhance.Sharpness(img).enhance(1.3)
        img = ImageEnhance.Contrast(img).enhance(1.1)
        buf = io.BytesIO(); img.save(buf,format="PNG"); return buf.getvalue()
    except Exception: return img_bytes


def get_pipeline_diagram_html():
    nodes = ""
    for i,(icon,label,col) in enumerate(PIPELINE_STEPS):
        is_last = i==len(PIPELINE_STEPS)-1
        nodes += f"""<div style="display:flex;flex-direction:column;align-items:center;gap:4px;min-width:72px;">
            <div style="width:50px;height:50px;border-radius:50%;background:rgba(0,0,0,0.4);border:2px solid {col};
                        display:flex;align-items:center;justify-content:center;font-size:1.3rem;
                        box-shadow:0 0 10px {col}44;">{icon}</div>
            <div style="font-size:0.6rem;color:#94a3b8;text-align:center;max-width:68px;text-transform:uppercase;">{label}</div>
        </div>"""
        if not is_last:
            nc = PIPELINE_STEPS[i+1][2]
            nodes += f'<div style="flex:1;height:2px;background:linear-gradient(90deg,{col},{nc});margin-top:-24px;min-width:16px;opacity:0.6;"></div>'
    return f"""<div style="background:rgba(15,23,42,0.8);border:1px solid rgba(0,212,255,0.2);
                border-radius:12px;padding:16px 20px;margin-bottom:16px;overflow-x:auto;">
        <div style="font-size:0.68rem;color:#64748b;text-transform:uppercase;letter-spacing:2px;margin-bottom:12px;">
            🤖 AI PROCESSING PIPELINE — REPLICATE SDXL + CONTROLNET ARCHITECTURE</div>
        <div style="display:flex;align-items:center;gap:8px;min-width:560px;">{nodes}</div></div>"""
