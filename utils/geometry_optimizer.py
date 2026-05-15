"""
PedSafe AI — Dynamic Sustainable Street Allocation Engine
Applies NACTO standards and pedestrian-first urban planning to intelligently
reallocate existing road space for maximum safety and sustainability.
"""

# ── NACTO & Urban Planning Constants ──────────────────────────────────────────
NACTO = {
    "lane_min_m":        3.0,   # Minimum urban lane width (NACTO Urban Streets)
    "lane_standard_m":   3.3,   # Standard urban lane
    "lane_suburban_m":   3.6,   # Suburban / expressway lane
    "cycle_min_m":       1.5,   # Minimum protected cycling lane
    "cycle_preferred_m": 2.0,   # Preferred cycling lane
    "sidewalk_min_m":    1.8,   # Absolute minimum ADA-compliant
    "sidewalk_standard_m":3.0,  # Standard pedestrian zone
    "sidewalk_transit_m":4.5,   # High-pedestrian transit corridor
    "tree_buffer_m":     0.6,   # Minimum tree planting strip
    "parking_m":         2.4,   # Standard parallel parking
    "median_min_m":      1.2,   # Minimum median / refuge island
    "crossing_optimal_m":6.0,   # Max comfortable crossing width (one signal phase)
    "speed_walk_zone":   30,    # km/h — pedestrian-friendly speed limit
    "speed_urban":       50,    # km/h — standard urban
}

SCORE_WEIGHTS = {
    "safety":        0.30,
    "accessibility": 0.25,
    "sustainability":0.20,
    "mobility":      0.15,
    "walkability":   0.10,
}


# ── Urban DNA Score ─────────────────────────────────────────────────────────────
def compute_urban_dna(danger: float, accessibility: float, sustainability: float,
                      walkability: float, cycling_m: float, trees: int) -> dict:
    """
    Computes a combined 'Urban DNA Score' (0–100) from multiple sub-dimensions.
    Returns dict with overall score and breakdown.
    """
    safety_s      = max(0, (10 - danger) / 10 * 100)
    access_s      = float(accessibility)
    sustain_s     = float(sustainability)
    mobility_s    = min(100, cycling_m / NACTO["cycle_preferred_m"] * 60 + trees * 5)
    walkability_s = float(walkability)

    overall = (
        safety_s      * SCORE_WEIGHTS["safety"] +
        access_s      * SCORE_WEIGHTS["accessibility"] +
        sustain_s     * SCORE_WEIGHTS["sustainability"] +
        mobility_s    * SCORE_WEIGHTS["mobility"] +
        walkability_s * SCORE_WEIGHTS["walkability"]
    )
    grade = (
        "S+ PLATINUM" if overall >= 85 else
        "A  GOLD"     if overall >= 70 else
        "B  SILVER"   if overall >= 55 else
        "C  BRONZE"   if overall >= 40 else
        "D  CRITICAL"
    )
    return {
        "overall":        round(overall, 1),
        "grade":          grade,
        "safety":         round(safety_s, 1),
        "accessibility":  round(access_s, 1),
        "sustainability": round(sustain_s, 1),
        "mobility":       round(mobility_s, 1),
        "walkability":    round(walkability_s, 1),
    }


# ── Geometry Optimizer ──────────────────────────────────────────────────────────
def optimize_street_geometry(
    road_width_m:      float,
    num_lanes:         int,
    sidewalk_width_m:  float,
    has_cycling:       bool,
    has_parking:       bool,
    vehicle_speed:     float,
    pedestrian_density:str = "medium",   # low / medium / high
    target_lanes:      int = None,
    target_sidewalk_m: float = None,
    target_cycling_m:  float = None,
    target_trees:      int = None,
) -> dict:
    """
    NACTO-compliant street geometry optimizer.

    Given the current street cross-section, redistributes road space to:
    - maximize pedestrian safety
    - add cycling infrastructure
    - expand sidewalks
    - plant trees
    - reduce vehicle dominance

    Returns a full before/after geometry dict with score deltas.
    """
    # ── Inventory current street space ──────────────────────────────────────
    parking_w   = NACTO["parking_m"] if has_parking else 0.0
    cycling_w   = NACTO["cycle_preferred_m"] if has_cycling else 0.0
    sw_each     = max(sidewalk_width_m, 0.5)
    sw_total    = sw_each * 2
    current_lane_w = (road_width_m - sw_total - cycling_w * 2 - parking_w) / max(num_lanes, 1)
    current_lane_w = max(current_lane_w, 2.5)
    total_carriageway = current_lane_w * num_lanes

    # ── Apply NACTO optimization ─────────────────────────────────────────────
    opt_lanes    = target_lanes   if target_lanes   else max(2, num_lanes - (1 if num_lanes >= 4 else 0))
    opt_cycle_m  = target_cycling_m if target_cycling_m else NACTO["cycle_preferred_m"]
    opt_lane_w   = NACTO["lane_min_m"] if vehicle_speed <= 40 else NACTO["lane_standard_m"]

    # Pedestrian zone width driven by density
    ped_min = {"low": 2.0, "medium": 3.0, "high": 4.5}.get(pedestrian_density, 3.0)
    opt_sw_m = target_sidewalk_m if target_sidewalk_m else max(ped_min, sidewalk_width_m + 1.0)

    # Calculate freed space from lane reduction
    saved_lane_space = (num_lanes - opt_lanes) * current_lane_w
    saved_lane_space += (current_lane_w - opt_lane_w) * opt_lanes
    saved_parking    = parking_w  # Remove parking if we have it (reallocate)
    total_freed      = saved_lane_space + saved_parking

    # Allocate freed space: cycling + sidewalk expansion + trees
    cycling_each = min(opt_cycle_m, total_freed / 3)
    sw_expansion = min(total_freed / 3, opt_sw_m - sw_each)
    tree_buffer  = max(0, total_freed - cycling_each * 2 - sw_expansion * 2)
    opt_sw_m     = sw_each + sw_expansion
    trees_added  = target_trees if target_trees else int(tree_buffer / 6)  # 1 tree per 6m of buffer

    # New total geometry
    opt_road_total = (opt_lane_w * opt_lanes + cycling_each * 2 + opt_sw_m * 2 + tree_buffer)

    # ── Score deltas ─────────────────────────────────────────────────────────
    # Danger reduction: fewer lanes, narrower lanes, lower speed, better crossings
    danger_reduction = round(
        (num_lanes - opt_lanes) * 0.5 +
        max(0, (vehicle_speed - NACTO["speed_walk_zone"]) / 40) * 1.5 +
        (1.0 if cycling_each > 0 else 0) +
        (0.5 if opt_sw_m >= NACTO["sidewalk_standard_m"] else 0),
        1
    )

    # Accessibility gain: wider sidewalks + cycling + trees
    access_gain = round(
        min(30, (opt_sw_m - sw_each) * 5 +
            (cycling_each / NACTO["cycle_preferred_m"]) * 10 +
            trees_added * 0.5),
        1
    )

    # Sustainability gain: trees + cycling + reduced vehicles
    sustain_gain = round(
        trees_added * 1.5 +
        cycling_each * 3 +
        (num_lanes - opt_lanes) * 2,
        1
    )

    # Walkability gain: sidewalk width is primary driver
    walk_gain = round(
        (opt_sw_m / NACTO["sidewalk_transit_m"]) * 15 +
        (1.5 if trees_added > 0 else 0),
        1
    )

    # Carbon saved: cycling replaces car trips
    cycling_share_increase = min(0.15, cycling_each / 4.0 * 0.10)
    daily_trips_est = 5000  # typical intersection
    modal_shift_trips = daily_trips_est * cycling_share_increase
    carbon_saved_day = round(modal_shift_trips * 0.21, 1)  # 0.21 kg CO2/km avg car

    # ── Crossing optimization ────────────────────────────────────────────────
    crossing_m = opt_lanes * opt_lane_w + cycling_each * 2
    phase_ok = crossing_m <= NACTO["crossing_optimal_m"]

    return {
        # Before
        "before": {
            "road_width_m":     round(road_width_m, 1),
            "num_lanes":        num_lanes,
            "lane_width_m":     round(current_lane_w, 2),
            "sidewalk_m":       round(sw_each, 1),
            "cycling_m":        round(cycling_w, 1),
            "parking_m":        round(parking_w, 1),
            "carriageway_m":    round(total_carriageway, 1),
            "vehicle_space_pct":round(total_carriageway / road_width_m * 100, 0),
        },
        # After
        "after": {
            "road_width_m":     round(opt_road_total, 1),
            "num_lanes":        opt_lanes,
            "lane_width_m":     round(opt_lane_w, 2),
            "sidewalk_m":       round(opt_sw_m, 1),
            "cycling_m":        round(cycling_each, 1),
            "tree_buffer_m":    round(tree_buffer, 1),
            "trees_added":      trees_added,
            "carriageway_m":    round(opt_lane_w * opt_lanes, 1),
            "vehicle_space_pct":round((opt_lane_w * opt_lanes) / opt_road_total * 100, 0),
            "ped_space_pct":    round((opt_sw_m * 2 + tree_buffer) / opt_road_total * 100, 0),
        },
        # Gains
        "gains": {
            "danger_reduction":  danger_reduction,
            "access_gain":       access_gain,
            "sustain_gain":      sustain_gain,
            "walk_gain":         walk_gain,
            "carbon_saved_day":  carbon_saved_day,
            "trees_added":       trees_added,
            "crossing_m":        round(crossing_m, 1),
            "crossing_safe":     phase_ok,
            "speed_target":      NACTO["speed_walk_zone"],
        },
        # Explanations
        "reasoning": _build_reasoning(num_lanes, opt_lanes, sw_each, opt_sw_m,
                                       cycling_each, trees_added, vehicle_speed, current_lane_w),
    }


def _build_reasoning(nl_before, nl_after, sw_before, sw_after,
                     cycle_m, trees, speed, old_lane_w) -> list[str]:
    reasons = []
    if nl_before > nl_after:
        reasons.append(f"▼ Reduced from {nl_before} to {nl_after} lanes — NACTO urban standard (excess capacity removed)")
    if sw_after > sw_before:
        reasons.append(f"▲ Sidewalk widened: {sw_before:.1f}m → {sw_after:.1f}m — pedestrian-priority zone established")
    if cycle_m > 0:
        reasons.append(f"✦ Protected {cycle_m:.1f}m cycling lane added each side — modal shift enabled")
    if trees > 0:
        reasons.append(f"✦ +{trees} trees planted — urban heat island mitigation + pedestrian comfort")
    if speed > NACTO["speed_walk_zone"]:
        reasons.append(f"▼ Target speed reduction: {speed:.0f} → {NACTO['speed_walk_zone']} km/h — pedestrian survival probability increases from 15% to 90%")
    if old_lane_w > NACTO["lane_min_m"]:
        reasons.append(f"▼ Lane width optimized: {old_lane_w:.1f}m → {NACTO['lane_min_m']}m — naturally calms traffic (NACTO)")
    return reasons


# ── NACTO Compliance Checker ────────────────────────────────────────────────────
def check_nacto_compliance(row: dict) -> list[dict]:
    """Returns list of NACTO compliance violations for an intersection."""
    violations = []
    sw = row.get("sidewalk_width", 1.0)
    lanes = int(row.get("num_lanes", 4))
    speed = row.get("vehicle_speed", 50)
    rw = row.get("road_width", 12)
    lane_w = rw / max(lanes, 1)

    if sw < NACTO["sidewalk_min_m"]:
        violations.append({"severity": "CRITICAL", "standard": "NACTO/ADA",
                           "issue": f"Sidewalk {sw:.1f}m < {NACTO['sidewalk_min_m']}m minimum",
                           "fix": f"Widen to ≥{NACTO['sidewalk_standard_m']}m"})
    if not row.get("has_crossing"):
        violations.append({"severity": "CRITICAL", "standard": "NACTO",
                           "issue": "No marked pedestrian crossing",
                           "fix": "Install LED-embedded zebra crossing with signal phase"})
    if speed > NACTO["speed_walk_zone"]:
        violations.append({"severity": "HIGH", "standard": "WHO Safe Streets",
                           "issue": f"Speed {speed:.0f} km/h exceeds 30 km/h pedestrian-safe limit",
                           "fix": "Traffic calming, speed table, narrowed lanes"})
    if not row.get("has_ramp"):
        violations.append({"severity": "HIGH", "standard": "ADA/UNCRPD",
                           "issue": "No accessibility ramp (universal design violation)",
                           "fix": "Install curb cuts + tactile paving at all corners"})
    if not row.get("has_lighting"):
        violations.append({"severity": "MEDIUM", "standard": "NACTO/IES",
                           "issue": "Inadequate street lighting (night pedestrian risk)",
                           "fix": "Solar LED uniform lighting ≥10 lux on sidewalks"})
    if lane_w > NACTO["lane_suburban_m"]:
        violations.append({"severity": "MEDIUM", "standard": "NACTO",
                           "issue": f"Lane width {lane_w:.1f}m encourages speeding",
                           "fix": f"Narrow to {NACTO['lane_standard_m']}m + add cycle lanes"})
    if row.get("green_cover_pct", 0) < 10:
        violations.append({"severity": "LOW", "standard": "WHO Urban Green",
                           "issue": "Green cover <10% — heat island risk",
                           "fix": "Plant native trees every 6m along sidewalk"})
    return violations
