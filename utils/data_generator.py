"""
PedSafe AI — Bengaluru Street Data Generator
Generates realistic synthetic street/intersection data for Bengaluru
using real coordinates and street names.
"""

import numpy as np
import pandas as pd
import json
import os

# ── Real Bengaluru intersections with approximate lat/lon ──────────────────────
BENGALURU_LOCATIONS = [
    {"name": "Tin Factory Junction", "lat": 12.9983, "lon": 77.6698, "zone": "East"},
    {"name": "KR Puram Signal", "lat": 13.0027, "lon": 77.6943, "zone": "East"},
    {"name": "Hebbal Flyover Junction", "lat": 13.0358, "lon": 77.5970, "zone": "North"},
    {"name": "Marathahalli Bridge", "lat": 12.9562, "lon": 77.7006, "zone": "East"},
    {"name": "Koramangala 80ft Road", "lat": 12.9352, "lon": 77.6245, "zone": "South"},
    {"name": "Jayanagar 4th Block", "lat": 12.9253, "lon": 77.5832, "zone": "South"},
    {"name": "MG Road Brigade Junction", "lat": 12.9758, "lon": 77.6095, "zone": "Central"},
    {"name": "Indiranagar 100ft Road", "lat": 12.9784, "lon": 77.6408, "zone": "East"},
    {"name": "Whitefield Main Road", "lat": 12.9698, "lon": 77.7499, "zone": "East"},
    {"name": "Electronic City Phase 1", "lat": 12.8452, "lon": 77.6602, "zone": "South"},
    {"name": "Bannerghatta Road Gottigere", "lat": 12.8606, "lon": 77.5990, "zone": "South"},
    {"name": "Yelahanka New Town", "lat": 13.1006, "lon": 77.5963, "zone": "North"},
    {"name": "Rajajinagar Main Circle", "lat": 12.9917, "lon": 77.5554, "zone": "West"},
    {"name": "Malleshwaram 8th Cross", "lat": 13.0012, "lon": 77.5674, "zone": "West"},
    {"name": "Vijayanagar Circle", "lat": 12.9714, "lon": 77.5373, "zone": "West"},
    {"name": "Banashankari Temple Road", "lat": 12.9254, "lon": 77.5483, "zone": "South"},
    {"name": "JP Nagar 6th Phase", "lat": 12.9082, "lon": 77.5876, "zone": "South"},
    {"name": "HSR Layout Sector 7", "lat": 12.9121, "lon": 77.6445, "zone": "South"},
    {"name": "Domlur Junction", "lat": 12.9609, "lon": 77.6387, "zone": "Central"},
    {"name": "Yeshwanthpur Circle", "lat": 13.0218, "lon": 77.5490, "zone": "North"},
    {"name": "Nagawara Junction", "lat": 13.0474, "lon": 77.6252, "zone": "North"},
    {"name": "KG Road City Market", "lat": 12.9741, "lon": 77.5761, "zone": "Central"},
    {"name": "Richmond Circle", "lat": 12.9618, "lon": 77.5996, "zone": "Central"},
    {"name": "Shivajinagar Bus Stand", "lat": 12.9873, "lon": 77.5983, "zone": "Central"},
    {"name": "Lalbagh West Gate", "lat": 12.9512, "lon": 77.5848, "zone": "South"},
    {"name": "Sarjapur Road Agara", "lat": 12.9161, "lon": 77.6762, "zone": "East"},
    {"name": "Devanahalli Road", "lat": 13.2457, "lon": 77.7122, "zone": "North"},
    {"name": "Tumkur Road Peenya", "lat": 13.0329, "lon": 77.5211, "zone": "West"},
    {"name": "Old Airport Road", "lat": 12.9893, "lon": 77.6452, "zone": "East"},
    {"name": "Hoskote Town Circle", "lat": 13.0704, "lon": 77.7988, "zone": "East"},
]

np.random.seed(42)


def _clamp(val, lo, hi):
    return max(lo, min(hi, val))


def generate_intersection_data() -> pd.DataFrame:
    """
    Returns a DataFrame of 30 Bengaluru intersections with realistic feature values
    and computed danger / accessibility / sustainability scores.
    """
    records = []

    for i, loc in enumerate(BENGALURU_LOCATIONS):
        zone = loc["zone"]

        # ── Raw feature generation (zone-aware) ────────────────────────────────
        is_central = zone == "Central"
        is_north   = zone == "North"

        sidewalk_width   = round(np.random.uniform(0.0,  3.5), 2)   # metres
        crossing_width   = round(np.random.uniform(2.0,  8.0), 2)   # metres
        road_width       = round(np.random.uniform(6.0, 24.0), 2)   # metres
        traffic_intensity= round(np.random.uniform(0.2,  1.0), 2)   # 0–1
        has_footpath     = int(np.random.choice([0, 1], p=[0.45, 0.55]))
        has_crossing     = int(np.random.choice([0, 1], p=[0.35, 0.65]))
        has_signals      = int(np.random.choice([0, 1], p=[0.40, 0.60]))
        has_lighting     = int(np.random.choice([0, 1], p=[0.30, 0.70]))
        has_ramp         = int(np.random.choice([0, 1], p=[0.70, 0.30]))
        has_tactile      = int(np.random.choice([0, 1], p=[0.75, 0.25]))
        green_cover_pct  = round(np.random.uniform(0.0, 35.0), 1)   # %
        vehicle_speed    = round(np.random.uniform(20.0, 70.0), 1)  # km/h
        intersection_complexity = round(np.random.uniform(0.3, 1.0), 2)
        sidewalk_continuity     = round(np.random.uniform(0.1, 1.0), 2)
        num_lanes        = int(np.random.choice([2, 3, 4, 5, 6]))
        accident_history = int(np.random.randint(0, 15))            # past 3 yrs
        near_school_hospital = int(np.random.choice([0, 1], p=[0.60, 0.40]))

        # ── Danger Score (0–10, higher = more dangerous) ───────────────────────
        danger = (
            (1 - has_footpath)       * 1.5 +
            (1 - has_crossing)       * 1.2 +
            (1 - has_signals)        * 1.0 +
            (1 - has_lighting)       * 0.8 +
            traffic_intensity        * 1.5 +
            (vehicle_speed / 70)     * 1.2 +
            intersection_complexity  * 1.0 +
            (accident_history / 14)  * 1.3
        )
        danger = round(_clamp(danger / 9.5 * 10, 0, 10), 2)

        # ── Accessibility Score (0–100) ─────────────────────────────────────────
        accessibility = (
            has_ramp          * 20 +
            has_tactile       * 15 +
            has_footpath      * 20 +
            has_crossing      * 15 +
            sidewalk_continuity * 20 +
            (sidewalk_width / 3.5) * 10
        )
        accessibility = round(_clamp(accessibility, 0, 100), 1)

        # ── Sustainability Score (0–100) ────────────────────────────────────────
        sustainability = (
            (green_cover_pct / 35) * 30 +
            has_footpath           * 20 +
            (1 - traffic_intensity)* 25 +
            (1 - vehicle_speed / 70) * 15 +
            sidewalk_continuity    * 10
        )
        sustainability = round(_clamp(sustainability, 0, 100), 1)

        # ── Walkability Index (0–100) ───────────────────────────────────────────
        walkability = round((100 - danger * 10) * 0.4 +
                            accessibility * 0.35 +
                            sustainability * 0.25, 1)
        walkability = _clamp(walkability, 0, 100)

        # ── Carbon baseline (kg CO₂/day at intersection) ───────────────────────
        carbon_baseline = round(traffic_intensity * vehicle_speed * road_width * 0.12, 1)

        records.append({
            "id":                    i + 1,
            "name":                  loc["name"],
            "lat":                   loc["lat"],
            "lon":                   loc["lon"],
            "zone":                  zone,
            # raw features
            "sidewalk_width":        sidewalk_width,
            "crossing_width":        crossing_width,
            "road_width":            road_width,
            "traffic_intensity":     traffic_intensity,
            "has_footpath":          has_footpath,
            "has_crossing":          has_crossing,
            "has_signals":           has_signals,
            "has_lighting":          has_lighting,
            "has_ramp":              has_ramp,
            "has_tactile":           has_tactile,
            "green_cover_pct":       green_cover_pct,
            "vehicle_speed":         vehicle_speed,
            "intersection_complexity": intersection_complexity,
            "sidewalk_continuity":   sidewalk_continuity,
            "num_lanes":             num_lanes,
            "accident_history":      accident_history,
            "near_school_hospital":  near_school_hospital,
            # computed scores
            "danger_score":          danger,
            "accessibility_score":   accessibility,
            "sustainability_score":  sustainability,
            "walkability_index":     walkability,
            "carbon_baseline":       carbon_baseline,
            # meta
            "redesigned":            False,
            "flood_risk":            "MEDIUM",
            "notes":                 "",
        })

    df = pd.DataFrame(records)

    # ── FIX 1: Override with ground-truth values for famous junctions ───────────
    REALISTIC_OVERRIDES = {
        'Tin Factory Junction': {
            'danger_score': 9.2, 'accessibility_score': 12, 'sustainability_score': 8,
            'walkability_index': 11, 'sidewalk_width': 0.3, 'has_tactile': 0,
            'has_crossing': 0, 'vehicle_speed': 68,
            'traffic_intensity': 0.95, 'has_lighting': 0, 'flood_risk': 'HIGH',
            'notes': 'High-density bus stop area. No pedestrian crossings, extreme conflict with heavy vehicles.'
        },
        'Marathahalli Bridge': {
            'danger_score': 8.7, 'accessibility_score': 18, 'sustainability_score': 12,
            'walkability_index': 16, 'sidewalk_width': 0.5, 'has_tactile': 0,
            'has_crossing': 1, 'vehicle_speed': 55,
            'traffic_intensity': 0.88, 'has_lighting': 1, 'flood_risk': 'MEDIUM',
            'notes': 'Narrow footpath on bridge approach. High pedestrian-vehicle conflict.'
        },
        'Hebbal Flyover Junction': {
            'danger_score': 8.1, 'accessibility_score': 22, 'sustainability_score': 15,
            'walkability_index': 20, 'sidewalk_width': 0.0, 'has_tactile': 0,
            'has_crossing': 0, 'vehicle_speed': 72,
            'traffic_intensity': 0.82, 'has_lighting': 1, 'flood_risk': 'LOW',
            'notes': 'Zero pedestrian infrastructure. Pedestrians cross 6-lane road informally.'
        },
        'Indiranagar 100ft Road': {
            'danger_score': 5.4, 'accessibility_score': 48, 'sustainability_score': 42,
            'walkability_index': 51, 'sidewalk_width': 1.2, 'has_tactile': 0,
            'has_crossing': 1, 'vehicle_speed': 38,
            'traffic_intensity': 0.61, 'has_lighting': 1, 'flood_risk': 'LOW',
            'notes': 'Better than average but footpath often obstructed by parking.'
        },
        'Koramangala 80ft Road': {
            'danger_score': 6.1, 'accessibility_score': 41, 'sustainability_score': 38,
            'walkability_index': 44, 'sidewalk_width': 0.9, 'has_tactile': 0,
            'has_crossing': 1, 'vehicle_speed': 42,
            'traffic_intensity': 0.70, 'has_lighting': 1, 'flood_risk': 'MEDIUM',
            'notes': 'Footpath present but inconsistent width. Missing tactile paving.'
        },
    }

    for location, values in REALISTIC_OVERRIDES.items():
        mask = df['name'] == location
        if mask.any():
            for col, val in values.items():
                if col in df.columns:
                    df.loc[mask, col] = val

    return df



def apply_redesign(row: pd.Series) -> dict:
    """
    Given a row (intersection), compute post-redesign scores and deltas.
    Returns a dict with improved values and sustainability gains.
    """
    r = row.to_dict()

    # ── Apply interventions ────────────────────────────────────────────────────
    new_sidewalk_width   = max(r["sidewalk_width"],    2.5)
    new_crossing_width   = max(r["crossing_width"],    5.0)
    new_traffic_intensity= max(r["traffic_intensity"] * 0.70, 0.1)
    new_vehicle_speed    = max(r["vehicle_speed"] * 0.75, 20.0)
    new_green_cover      = min(r["green_cover_pct"] + 15.0, 40.0)
    new_sidewalk_cont    = min(r["sidewalk_continuity"] + 0.25, 1.0)

    # Force all boolean features to 1 after redesign
    new_has_footpath = new_has_crossing = new_has_signals = 1
    new_has_lighting = new_has_ramp = new_has_tactile = 1

    # ── Recompute scores ───────────────────────────────────────────────────────
    new_danger = (
        (1 - new_has_footpath)        * 1.5 +
        (1 - new_has_crossing)        * 1.2 +
        (1 - new_has_signals)         * 1.0 +
        (1 - new_has_lighting)        * 0.8 +
        new_traffic_intensity         * 1.5 +
        (new_vehicle_speed / 70)      * 1.2 +
        r["intersection_complexity"]  * 0.6 +
        (r["accident_history"] / 14)  * 0.5
    )
    new_danger = round(_clamp(new_danger / 9.5 * 10, 0, 10), 2)

    new_accessibility = round(_clamp(
        new_has_ramp        * 20 +
        new_has_tactile     * 15 +
        new_has_footpath    * 20 +
        new_has_crossing    * 15 +
        new_sidewalk_cont   * 20 +
        (new_sidewalk_width / 3.5) * 10,
        0, 100
    ), 1)

    new_sustainability = round(_clamp(
        (new_green_cover / 35)       * 30 +
        new_has_footpath             * 20 +
        (1 - new_traffic_intensity)  * 25 +
        (1 - new_vehicle_speed / 70) * 15 +
        new_sidewalk_cont            * 10,
        0, 100
    ), 1)

    new_walkability = round(_clamp(
        (100 - new_danger * 10) * 0.4 +
        new_accessibility * 0.35 +
        new_sustainability * 0.25,
        0, 100
    ), 1)

    new_carbon = round(new_traffic_intensity * new_vehicle_speed * r["road_width"] * 0.12, 1)
    carbon_saved = round(r["carbon_baseline"] - new_carbon, 1)

    # ── Walking trips increase ─────────────────────────────────────────────────
    walk_increase_pct = round(
        (new_walkability - r["walkability_index"]) / max(r["walkability_index"], 1) * 100, 1
    )

    return {
        "redesigned":                 True,
        "redesigned_danger":          new_danger,
        "redesigned_accessibility":   new_accessibility,
        "redesigned_sustainability":  new_sustainability,
        "redesigned_walkability":     new_walkability,
        "redesigned_carbon":          new_carbon,
        "carbon_saved_per_day":       max(carbon_saved, 0),
        "walk_increase_pct":          max(walk_increase_pct, 0),
        "danger_reduction":           round(r["danger_score"] - new_danger, 2),
        "accessibility_gain":         round(new_accessibility - r["accessibility_score"], 1),
        "sustainability_gain":        round(new_sustainability - r["sustainability_score"], 1),
    }


def get_risk_category(score: float) -> str:
    if score >= 7.0:
        return "HIGH RISK"
    elif score >= 4.5:
        return "MEDIUM RISK"
    else:
        return "LOW RISK"


def get_risk_color(score: float) -> str:
    if score >= 7.0:
        return "#ef4444"   # red
    elif score >= 4.5:
        return "#f59e0b"   # amber
    else:
        return "#22c55e"   # green


def get_risk_emoji(score: float) -> str:
    if score >= 7.0:
        return "🔴"
    elif score >= 4.5:
        return "🟡"
    else:
        return "🟢"


def get_recommendations(row: pd.Series) -> list[dict]:
    """Returns a list of actionable redesign recommendations for an intersection."""
    r = row.to_dict()
    recs = []

    if not r["has_footpath"] or r["sidewalk_width"] < 1.5:
        recs.append({
            "icon": "🚶",
            "title": "Widen Sidewalks",
            "desc": "Install 2.5 m min. accessible footpaths on both sides",
            "impact": "High",
            "cost": "Medium",
            "sdg": "SDG 11"
        })
    if not r["has_crossing"]:
        recs.append({
            "icon": "🦓",
            "title": "Zebra Crossing + Refuge Islands",
            "desc": "Add painted zebra crossing with raised platforms",
            "impact": "High",
            "cost": "Low",
            "sdg": "SDG 3"
        })
    if not r["has_signals"]:
        recs.append({
            "icon": "🚦",
            "title": "Smart Pedestrian Signals",
            "desc": "Timer-based signals with auditory cues for visually impaired",
            "impact": "High",
            "cost": "Medium",
            "sdg": "SDG 11"
        })
    if not r["has_lighting"]:
        recs.append({
            "icon": "💡",
            "title": "Solar-Powered Street Lighting",
            "desc": "Install solar LED lights at crossings and sidewalks",
            "impact": "Medium",
            "cost": "Low",
            "sdg": "SDG 7"
        })
    if not r["has_ramp"]:
        recs.append({
            "icon": "♿",
            "title": "Universal Access Ramps",
            "desc": "Curb cuts and 1:12 ramps for wheelchair/elderly access",
            "impact": "High",
            "cost": "Low",
            "sdg": "SDG 10"
        })
    if not r["has_tactile"]:
        recs.append({
            "icon": "👁️",
            "title": "Tactile Paving Strips",
            "desc": "Detectable warning strips for visually impaired navigation",
            "impact": "High",
            "cost": "Low",
            "sdg": "SDG 10"
        })
    if r["green_cover_pct"] < 15:
        recs.append({
            "icon": "🌳",
            "title": "Urban Green Corridor",
            "desc": "Plant native trees & rain gardens along sidewalk buffer zone",
            "impact": "Medium",
            "cost": "Low",
            "sdg": "SDG 13"
        })
    if r["vehicle_speed"] > 45:
        recs.append({
            "icon": "⚠️",
            "title": "Traffic Calming Measures",
            "desc": "Speed tables, chicanes and 30 km/h zone signage",
            "impact": "High",
            "cost": "Medium",
            "sdg": "SDG 3"
        })
    if r["num_lanes"] >= 4:
        recs.append({
            "icon": "🚲",
            "title": "Protected Cycling Lane",
            "desc": "Convert outer lane to protected cycling/micro-mobility lane",
            "impact": "Medium",
            "cost": "Medium",
            "sdg": "SDG 13"
        })

    # Always suggest this
    recs.append({
        "icon": "📡",
        "title": "Smart Pedestrian Counter",
        "desc": "IoT footfall sensor to optimise signal timing dynamically",
        "impact": "Medium",
        "cost": "Low",
        "sdg": "SDG 9"
    })

    return recs
