"""
PedSafe AI — Sustainability & Carbon Engine
All formulas are based on published urban-planning literature:
- ITDP (Institute for Transportation & Development Policy)
- WHO Pedestrian Safety Guidelines
- IPCC AR6 transport emissions factors
"""

import numpy as np


# ── Constants ───────────────────────────────────────────────────────────────────
# Average CO₂ per km per vehicle (two-wheeler dominated Bengaluru traffic)
CO2_PER_KM_VEHICLE = 0.089          # kg CO₂/km (mix: car + 2-wheeler)
AVG_TRIP_LENGTH_KM = 3.2            # avg urban short trip in Bengaluru (km)
DAILY_PEDESTRIAN_TRIPS_BASE = 12000 # baseline pedestrian trips/day at a Bengaluru intersection
TREE_CO2_ABSORPTION_KG_PER_YEAR = 21.77  # avg urban tree (kg CO₂/year)
HEAT_ISLAND_REDUCTION_PER_TREE = 0.15    # °C per tree equivalent
TREES_PER_100M_GREEN_CORRIDOR = 8


def compute_sustainability_gains(before: dict, after: dict) -> dict:
    """
    Full sustainability report: carbon, walking, heat island, green cover.
    
    Parameters
    ----------
    before : dict  — row values before redesign
    after  : dict  — row values after redesign (from apply_redesign)
    """
    # ── Walking Trip Modal Shift ────────────────────────────────────────────────
    walk_increase_pct = after.get("walk_increase_pct", 0)
    new_walk_trips    = DAILY_PEDESTRIAN_TRIPS_BASE * (1 + walk_increase_pct / 100)
    shifted_trips     = new_walk_trips - DAILY_PEDESTRIAN_TRIPS_BASE  # vehicle → walk

    # ── Carbon Reduction (vehicles replaced) ───────────────────────────────────
    carbon_from_modal_shift = (
        shifted_trips * AVG_TRIP_LENGTH_KM * CO2_PER_KM_VEHICLE
    )  # kg/day
    carbon_from_speed_reduction = after.get("carbon_saved_per_day", 0)
    total_carbon_saved_day  = round(carbon_from_modal_shift + carbon_from_speed_reduction, 1)
    total_carbon_saved_year = round(total_carbon_saved_day * 365 / 1000, 2)  # tonnes/year

    # ── Green Cover & Heat Island ──────────────────────────────────────────────
    green_before = before.get("green_cover_pct", 0)
    green_after  = min(green_before + 15, 40)
    green_gain   = green_after - green_before
    trees_added  = int(green_gain / 100 * TREES_PER_100M_GREEN_CORRIDOR * 10)
    heat_island_reduction_c = round(trees_added * HEAT_ISLAND_REDUCTION_PER_TREE / 10, 2)
    tree_co2_offset_year    = round(trees_added * TREE_CO2_ABSORPTION_KG_PER_YEAR / 1000, 3)

    # ── Accident Cost Reduction ────────────────────────────────────────────────
    # Based on WHO: avg pedestrian accident costs ~₹4.5L in India
    danger_reduction = after.get("danger_reduction", 0)
    accident_reduction_pct = danger_reduction / 10
    annual_accidents_saved = round(
        before.get("accident_history", 0) / 3 * accident_reduction_pct, 1
    )  # per year
    economic_saving_lakh   = round(annual_accidents_saved * 4.5, 2)

    # ── Vehicle Dependency Reduction ───────────────────────────────────────────
    vehicle_reduction_pct = round(
        (before.get("traffic_intensity", 0) - after.get("redesigned_danger", 0) / 10 * 0.5)
        / max(before.get("traffic_intensity", 1), 0.01) * 100, 1
    )
    vehicle_reduction_pct = max(0, min(vehicle_reduction_pct, 35))

    # ── Walkability ─────────────────────────────────────────────────────────────
    walk_before = before.get("walkability_index", 0)
    walk_after  = after.get("redesigned_walkability", 0)
    walk_gain   = round(walk_after - walk_before, 1)

    # ── SDG Impact Mapping ──────────────────────────────────────────────────────
    sdg_impact = {
        "SDG 3 — Good Health": f"Accident risk ↓ {round(danger_reduction/10*100, 1)}%",
        "SDG 7 — Clean Energy": f"Solar lighting → saves ~{round(trees_added*0.05, 2)} MWh/yr",
        "SDG 10 — Reduced Inequalities": f"Accessibility +{after.get('accessibility_gain', 0)} pts",
        "SDG 11 — Sustainable Cities": f"Walkability +{walk_gain} pts",
        "SDG 13 — Climate Action": f"CO₂ saved {total_carbon_saved_year} tonnes/yr",
    }

    return {
        "walk_increase_pct":        round(walk_increase_pct, 1),
        "shifted_trips_per_day":    round(shifted_trips, 0),
        "carbon_saved_per_day_kg":  total_carbon_saved_day,
        "carbon_saved_per_year_tonnes": total_carbon_saved_year,
        "green_cover_gain_pct":     round(green_gain, 1),
        "trees_added":              trees_added,
        "heat_island_reduction_c":  heat_island_reduction_c,
        "tree_co2_offset_year_t":   tree_co2_offset_year,
        "annual_accidents_saved":   annual_accidents_saved,
        "economic_saving_lakh_inr": economic_saving_lakh,
        "vehicle_reduction_pct":    vehicle_reduction_pct,
        "walkability_gain":         walk_gain,
        "sdg_impact":               sdg_impact,
    }


def accessibility_grade(score: float) -> tuple[str, str]:
    """Returns (grade, description) for an accessibility score 0–100."""
    if score >= 80:
        return "A", "Excellent — Meets universal design standards"
    elif score >= 60:
        return "B", "Good — Minor improvements needed"
    elif score >= 40:
        return "C", "Fair — Significant gaps for disabled users"
    elif score >= 20:
        return "D", "Poor — Largely inaccessible"
    else:
        return "F", "Critical — Fails all accessibility standards"


def danger_narrative(row: dict) -> list[str]:
    """
    Returns a list of plain-English explanations for WHY an intersection is dangerous.
    Powers the Explainable AI panel.
    """
    reasons = []
    if not row.get("has_footpath", 1):
        reasons.append("🚫 No footpath — pedestrians walk on road carriageway")
    if not row.get("has_crossing", 1):
        reasons.append("🚫 No marked crossing — uncontrolled road crossing required")
    if not row.get("has_signals", 1):
        reasons.append("🚫 No pedestrian signals — no protected crossing phase")
    if not row.get("has_lighting", 1):
        reasons.append("🌑 No street lighting — night-time risk is critical")
    if row.get("vehicle_speed", 0) > 50:
        reasons.append(f"🏎️ High vehicle speed ({row['vehicle_speed']} km/h) — severe injury risk")
    if row.get("traffic_intensity", 0) > 0.7:
        reasons.append("🚗 Heavy traffic volume — crossing gap intervals very short")
    if row.get("intersection_complexity", 0) > 0.7:
        reasons.append("🔀 Complex multi-road intersection — high pedestrian conflict points")
    if row.get("accident_history", 0) > 7:
        reasons.append(f"⚠️ {row['accident_history']} accidents recorded in past 3 years")
    if row.get("sidewalk_width", 0) < 1.0:
        reasons.append(f"📏 Sidewalk only {row['sidewalk_width']}m wide — wheelchair/pushchair impossible")
    if not reasons:
        reasons.append("✅ This intersection meets basic safety thresholds")
    return reasons
