"""
PedSafe AI — Street Vision Module
Real-time street photos via Mapillary API + AI transformation via HuggingFace.
Falls back gracefully to Google Maps embed when no API keys are configured.
"""
import os
import io
import base64
import requests
from PIL import Image

# ── AI Future Image Registry ────────────────────────────────────────────────────
# Maps intersection name substrings → pre-generated AI future image filename
AI_FUTURE_IMAGE_MAP = {
    "Silk Board":     "silk_board_future.png",
    "KR Puram":       "kr_puram_future.png",
    "Marathahalli":   "marathahalli_future.png",
    "Richmond":       "richmond_circle_future.png",
    # All others fall back to the generic sustainable street image
}
GENERIC_FUTURE_IMAGE = "future_generic.png"

def get_future_image_path(intersection_name: str) -> str | None:
    """Returns the local path to the AI future vision image for a given intersection."""
    assets_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "street_visions")
    for keyword, filename in AI_FUTURE_IMAGE_MAP.items():
        if keyword.lower() in intersection_name.lower():
            p = os.path.join(assets_dir, filename)
            if os.path.exists(p):
                return p
    generic = os.path.join(assets_dir, GENERIC_FUTURE_IMAGE)
    return generic if os.path.exists(generic) else None


# ── Mapillary API — Real Street Photos ──────────────────────────────────────────
MAPILLARY_GRAPH_URL = "https://graph.mapillary.com/images"

def fetch_mapillary_photo(lat: float, lon: float, token: str, radius_m: int = 150) -> dict | None:
    """
    Fetches the nearest street-level image from Mapillary for given coordinates.
    Returns dict with keys: id, thumb_url, captured_at, compass_angle or None.
    Free API — get token at: https://www.mapillary.com/developer/api-documentation
    """
    try:
        params = {
            "fields": "id,geometry,thumb_1024_url,captured_at,compass_angle",
            "closeto": f"{lon},{lat}",
            "radius":  radius_m,
            "limit":   1,
            "access_token": token,
        }
        resp = requests.get(MAPILLARY_GRAPH_URL, params=params, timeout=8)
        resp.raise_for_status()
        data = resp.json()
        features = data.get("data", [])
        if not features:
            return None
        img = features[0]
        return {
            "id":          img.get("id"),
            "thumb_url":   img.get("thumb_1024_url"),
            "captured_at": img.get("captured_at", ""),
            "compass_angle": img.get("compass_angle", 0),
        }
    except Exception as e:
        print(f"[Mapillary] Error: {e}")
        return None


# ── HuggingFace img2img — AI Street Transformation ─────────────────────────────
HF_IMG2IMG_MODEL = "timbrooks/instruct-pix2pix"
HF_TXT2IMG_MODEL = "runwayml/stable-diffusion-v1-5"
HF_API_BASE = "https://api-inference.huggingface.co/models"

def _image_url_to_b64(image_url: str) -> str | None:
    """Downloads an image URL and returns base64-encoded bytes."""
    try:
        resp = requests.get(image_url, timeout=10)
        resp.raise_for_status()
        return base64.b64encode(resp.content).decode("utf-8")
    except Exception:
        return None

def transform_street_ai(
    current_image_url: str,
    intersection_name: str,
    hf_token: str,
    missing_features: list[str] = None,
) -> bytes | None:
    """
    Sends the real street photo to HuggingFace instruct-pix2pix model.
    Returns raw image bytes of the AI-transformed sustainable future street.
    """
    if missing_features is None:
        missing_features = []

    # Build a rich transformation prompt
    improvements = ", ".join(missing_features[:4]) if missing_features else "wide sidewalks, cycling lane, trees, LED signals"
    prompt = (
        f"Transform this Bengaluru India street into a sustainable smart city design: "
        f"add {improvements}, wide 3-metre pedestrian footpath with tactile paving, "
        f"protected green cycling lane, smart LED traffic signals, native tropical trees boulevard, "
        f"solar street lighting, zebra crossing, accessibility ramps, clean modern design. "
        f"Photorealistic, golden hour lighting, futuristic sustainable urban India."
    )

    # Download and encode the input image
    img_b64 = _image_url_to_b64(current_image_url)
    if not img_b64:
        return None

    headers = {"Authorization": f"Bearer {hf_token}", "Content-Type": "application/json"}
    payload = {
        "inputs":       prompt,
        "image":        img_b64,
        "parameters": {
            "num_inference_steps":    20,
            "image_guidance_scale":   1.5,
            "guidance_scale":         7.0,
        }
    }
    try:
        url = f"{HF_API_BASE}/{HF_IMG2IMG_MODEL}"
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        return resp.content   # raw image bytes
    except Exception as e:
        print(f"[HuggingFace img2img] Error: {e}")
        return None


def transform_street_ai_txt2img(
    intersection_name: str,
    zone: str,
    missing_features: list[str],
    hf_token: str,
) -> bytes | None:
    """
    Generates an AI future-vision street image using text-to-image (no source photo needed).
    Fallback if img2img fails.
    """
    improvements = ", ".join(missing_features[:5]) if missing_features else "wide sidewalks, cycling lane, trees"
    prompt = (
        f"{intersection_name} in Bengaluru India {zone} zone, sustainable urban redesign 2030, "
        f"street-level view: {improvements}, 3m wide footpath with tactile paving, "
        f"protected cycling lane, smart LED signals, native trees boulevard, solar lights, "
        f"zebra crossing with embedded LEDs, accessibility ramps, clean modern architecture, "
        f"Indian tropical urban setting, photorealistic, golden hour, high quality render."
    )
    headers = {"Authorization": f"Bearer {hf_token}", "Content-Type": "application/json"}
    payload = {"inputs": prompt, "parameters": {"num_inference_steps": 25, "width": 768, "height": 512}}
    try:
        url = f"{HF_API_BASE}/{HF_TXT2IMG_MODEL}"
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        return resp.content
    except Exception as e:
        print(f"[HuggingFace txt2img] Error: {e}")
        return None


# ── Google Maps Embed Fallback ──────────────────────────────────────────────────
def get_streetview_embed_url(lat: float, lon: float) -> str:
    return f"https://maps.google.com/maps?q={lat},{lon}&layer=c&cbll={lat},{lon}&z=18&output=embed"

def get_satellite_embed_url(lat: float, lon: float) -> str:
    return f"https://maps.google.com/maps?q={lat},{lon}&t=k&z=18&output=embed"

def get_streetview_iframe(lat: float, lon: float, height: int = 450) -> str:
    url = get_streetview_embed_url(lat, lon)
    return (
        f'<iframe src="{url}" width="100%" height="{height}" '
        f'style="border:0;border-radius:12px;" allowfullscreen loading="lazy"></iframe>'
    )

def get_satellite_iframe(lat: float, lon: float, height: int = 450) -> str:
    url = get_satellite_embed_url(lat, lon)
    return (
        f'<iframe src="{url}" width="100%" height="{height}" '
        f'style="border:0;border-radius:12px;" allowfullscreen loading="lazy"></iframe>'
    )


# ── Feature label builder ────────────────────────────────────────────────────────
def get_redesign_features(row: dict) -> list[dict]:
    """Returns list of improvement dicts for the future vision panel."""
    features = []
    if not row.get("has_footpath") or row.get("sidewalk_width", 0) < 1.5:
        features.append({"icon": "🚶", "label": "2.5m Wide Footpath",      "color": "#00ff88"})
    if not row.get("has_crossing"):
        features.append({"icon": "🦓", "label": "LED Zebra Crossing",      "color": "#00ff88"})
    if not row.get("has_signals"):
        features.append({"icon": "🚦", "label": "Smart Ped. Signals",      "color": "#00d4ff"})
    if not row.get("has_lighting"):
        features.append({"icon": "☀️", "label": "Solar Street Lighting",   "color": "#f59e0b"})
    if not row.get("has_ramp"):
        features.append({"icon": "♿", "label": "Universal Access Ramps",  "color": "#7c3aed"})
    if not row.get("has_tactile"):
        features.append({"icon": "👁",  "label": "Tactile Paving Guide",   "color": "#00d4ff"})
    if row.get("green_cover_pct", 0) < 15:
        features.append({"icon": "🌳", "label": "Urban Green Canopy",      "color": "#00ff88"})
    if row.get("vehicle_speed", 0) > 45:
        features.append({"icon": "🛑", "label": "30 km/h Speed Zone",      "color": "#ff3b5c"})
    if row.get("num_lanes", 0) >= 4:
        features.append({"icon": "🚲", "label": "Protected Cycling Lane",  "color": "#00ff88"})
    features.append({"icon": "📡",     "label": "IoT Safety Sensors",      "color": "#00d4ff"})
    return features

def get_missing_feature_labels(row: dict) -> list[str]:
    """Returns plain-text list of missing features for AI prompt building."""
    labels = []
    if not row.get("has_footpath"):   labels.append("wide pedestrian footpath")
    if not row.get("has_crossing"):   labels.append("zebra crossing with LED markings")
    if not row.get("has_signals"):    labels.append("smart pedestrian traffic signals")
    if not row.get("has_lighting"):   labels.append("solar street lighting")
    if not row.get("has_ramp"):       labels.append("wheelchair accessibility ramps")
    if not row.get("has_tactile"):    labels.append("tactile paving for visually impaired")
    if row.get("green_cover_pct", 0) < 15: labels.append("native trees and rain gardens")
    if row.get("vehicle_speed", 0) > 45:   labels.append("traffic calming measures")
    if row.get("num_lanes", 0) >= 4:       labels.append("protected cycling lane")
    return labels
