"""
PedSafe AI — Urban Project Budget Estimator
INR-based construction cost estimation for street redesign projects.
Supports: Bangalore, Delhi, Mumbai, Hyderabad, Tier-2 cities.
"""

# ─── Unit Cost Database (INR) ────────────────────────────────────────────────────
# Base costs for Bangalore (FY 2024-25 BBMP/CPWD standard rates)
BASE_COSTS_BANGALORE = {
    "sidewalk_m2":           350,    # Concrete interlocking paver, per m²
    "tactile_paving_m2":     150,    # Tactile strip paving per m²
    "tree_plantation":       1800,   # Native tree + pit + guard + 1yr maintenance
    "smart_led_pole":        10500,  # 9m pole, LED 45W, smart dimming
    "bike_lane_m":           450,    # Per linear metre (marking + bollards)
    "ev_charger_7kw":       15000,   # Level 2 AC charger with civil work
    "smart_signal":         55000,   # Adaptive signal controller per junction
    "tactile_iot_sensor":    4500,   # Surface-mounted pedestrian counter + env sensor
    "drainage_upgrade_m":    1000,   # Covered RCC drain upgrade per linear metre
    "road_marking_m2":         60,   # Thermoplastic hot-mix markings per m²
    "public_bench":          2200,   # Galvanised steel bench with back, installed
    "accessibility_ramp":    3000,   # Each ramp cut + bituminous apron
    "rain_garden_m2":         400,   # Bioswale with plants, substrate, inlet
    "solar_canopy_m2":       1500,   # EV/parking canopy structure per m²
    "road_resurfacing_m2":    220,   # DBM + BC overlay per m²
    "bollard_unit":            550,  # Cast iron bollard installed
    "smart_parking_bay":     2800,   # Per bay with sensor + paint
    "traffic_sign":            450,  # Retro-reflective sign with post
}

# City multipliers relative to Bangalore base
CITY_MULTIPLIERS = {
    "Bangalore":   1.00,
    "Mumbai":      1.35,
    "Delhi":       1.20,
    "Hyderabad":   0.92,
    "Tier-2 City": 0.75,
}

# Labor as % of material cost (varies by city)
LABOR_RATIO = {
    "Bangalore":   0.38,
    "Mumbai":      0.45,
    "Delhi":       0.40,
    "Hyderabad":   0.35,
    "Tier-2 City": 0.30,
}

# Smart infrastructure overhead (design, installation, software licencing)
SMART_OVERHEAD_RATIO = {
    "Bangalore":   0.22,
    "Mumbai":      0.20,
    "Delhi":       0.22,
    "Hyderabad":   0.20,
    "Tier-2 City": 0.15,
}

CONTINGENCY_PCT = 0.10   # 10% contingency
GST_PCT         = 0.18   # 18% GST on construction

# Feature → list of (cost_key, qty_per_100m_street) mappings
FEATURE_COST_MAP = {
    "Smart Sidewalks": [
        ("sidewalk_m2",      200),   # 2m wide × 100m = 200 m²
        ("bollard_unit",      20),
    ],
    "Tactile Paving": [
        ("tactile_paving_m2", 100),
    ],
    "Public Seating": [
        ("public_bench",        8),
    ],
    "Universal Ramps": [
        ("accessibility_ramp",  4),
    ],
    "Green Corridors": [
        ("rain_garden_m2",     50),
        ("tree_plantation",     6),
    ],
    "Trees & Landscaping": [
        ("tree_plantation",    12),
    ],
    "Rain Gardens": [
        ("rain_garden_m2",     80),
    ],
    "Drainage Upgrades": [
        ("drainage_upgrade_m",100),
    ],
    "Smart Lighting": [
        ("smart_led_pole",     10),
    ],
    "EV Charging Stations": [
        ("ev_charger_7kw",      4),
        ("solar_canopy_m2",    20),
    ],
    "Smart Traffic Signals": [
        ("smart_signal",        2),
    ],
    "IoT Sensors": [
        ("tactile_iot_sensor", 10),
        ("traffic_sign",        6),
    ],
    "Bike Lanes": [
        ("bike_lane_m",       100),
        ("bollard_unit",       30),
        ("road_marking_m2",    50),
    ],
    "Road Markings": [
        ("road_marking_m2",   150),
        ("traffic_sign",        8),
    ],
    "Parking Optimization": [
        ("smart_parking_bay",  15),
        ("road_marking_m2",    30),
    ],
    "Traffic Calming": [
        ("road_resurfacing_m2",120),
        ("bollard_unit",        20),
        ("traffic_sign",         8),
    ],
}

# Category classification for cost breakdown
CATEGORY_MAP = {
    "sidewalk_m2":           "Material",
    "tactile_paving_m2":     "Material",
    "tree_plantation":       "Greenery",
    "smart_led_pole":        "Smart Infra",
    "bike_lane_m":           "Material",
    "ev_charger_7kw":        "Smart Infra",
    "smart_signal":          "Smart Infra",
    "tactile_iot_sensor":    "Smart Infra",
    "drainage_upgrade_m":    "Material",
    "road_marking_m2":       "Material",
    "public_bench":          "Material",
    "accessibility_ramp":    "Material",
    "rain_garden_m2":        "Greenery",
    "solar_canopy_m2":       "Smart Infra",
    "road_resurfacing_m2":   "Material",
    "bollard_unit":          "Material",
    "smart_parking_bay":     "Smart Infra",
    "traffic_sign":          "Material",
}


def get_unit_cost(cost_key: str, city: str) -> float:
    base = BASE_COSTS_BANGALORE.get(cost_key, 0)
    mult = CITY_MULTIPLIERS.get(city, 1.0)
    return base * mult


def estimate_project_budget(
    selected_features: list,
    road_length_m: float = 100.0,
    total_road_area_m2: float = 1400.0,
    city: str = "Bangalore",
) -> dict:
    """
    Calculates full project budget breakdown in INR.
    Returns detailed line items + summary totals.
    """
    multiplier   = CITY_MULTIPLIERS.get(city, 1.0)
    labor_ratio  = LABOR_RATIO.get(city, 0.38)
    smart_ratio  = SMART_OVERHEAD_RATIO.get(city, 0.22)
    scale_factor = road_length_m / 100.0

    line_items   = []
    material_total   = 0
    greenery_total   = 0
    smart_infra_base = 0

    for feature in selected_features:
        if feature not in FEATURE_COST_MAP:
            continue
        for cost_key, base_qty in FEATURE_COST_MAP[feature]:
            unit_cost = get_unit_cost(cost_key, city)
            qty       = base_qty * scale_factor
            cost      = unit_cost * qty
            category  = CATEGORY_MAP.get(cost_key, "Material")
            line_items.append({
                "feature":  feature,
                "item":     cost_key.replace("_", " ").title(),
                "qty":      round(qty, 1),
                "unit_cost":int(unit_cost),
                "cost_inr": int(cost),
                "category": category,
            })
            if category == "Greenery":
                greenery_total += cost
            elif category == "Smart Infra":
                smart_infra_base += cost
            else:
                material_total += cost

    # Remove duplicate feature entries (sum by item)
    seen = {}
    deduped = []
    for item in line_items:
        key = item["item"]
        if key in seen:
            seen[key]["cost_inr"] += item["cost_inr"]
            seen[key]["qty"]      += item["qty"]
        else:
            seen[key] = item.copy()
            deduped.append(seen[key])
    line_items = deduped

    raw_material  = material_total
    raw_greenery  = greenery_total
    raw_smart     = smart_infra_base

    labor_cost    = (raw_material + raw_greenery) * labor_ratio
    smart_overhead= raw_smart * smart_ratio
    sub_total     = raw_material + raw_greenery + raw_smart + labor_cost + smart_overhead
    contingency   = sub_total * CONTINGENCY_PCT
    gst           = sub_total * GST_PCT
    maintenance_annual = sub_total * 0.05   # 5% annual O&M estimate
    grand_total   = sub_total + contingency + gst

    def to_lakh(v): return round(v / 100000, 2)
    def to_cr(v):   return round(v / 10000000, 2)

    return {
        "city":           city,
        "road_length_m":  road_length_m,
        "line_items":     line_items,
        "material_inr":   int(raw_material),
        "greenery_inr":   int(raw_greenery),
        "smart_infra_inr":int(raw_smart),
        "labor_inr":      int(labor_cost),
        "smart_overhead_inr": int(smart_overhead),
        "contingency_inr":int(contingency),
        "gst_inr":        int(gst),
        "maintenance_annual_inr": int(maintenance_annual),
        "grand_total_inr":int(grand_total),
        "grand_total_lakh": to_lakh(grand_total),
        "grand_total_cr":   to_cr(grand_total),
        "material_lakh":    to_lakh(raw_material),
        "greenery_lakh":    to_lakh(raw_greenery),
        "smart_infra_lakh": to_lakh(raw_smart),
        "labor_lakh":       to_lakh(labor_cost),
    }


def format_inr(amount: int) -> str:
    """Format INR with Indian numbering system (lakhs/crores)."""
    if amount >= 10_000_000:
        return f"₹{amount/10_000_000:.2f} Cr"
    elif amount >= 100_000:
        return f"₹{amount/100_000:.2f} L"
    elif amount >= 1000:
        return f"₹{amount/1000:.1f}K"
    return f"₹{amount:,}"


def get_budget_pie_data(budget: dict) -> tuple:
    """Returns (labels, values, colors) for pie chart."""
    labels = ["Material","Labor","Smart Infra","Greenery","Contingency+GST"]
    values = [
        budget["material_inr"],
        budget["labor_inr"],
        budget["smart_infra_inr"] + budget.get("smart_overhead_inr", 0),
        budget["greenery_inr"],
        budget["contingency_inr"] + budget["gst_inr"],
    ]
    colors = ["#00d4ff","#7c3aed","#f59e0b","#00ff88","#ff3b5c"]
    return labels, values, colors


# ─── FIX 5: Geometry-wired budget calculator ─────────────────────────────────

def calculate_budget(
    street_length_m: float,
    geometry: dict,
    city_tier: str = 'metro',
) -> dict:
    """
    Calculate budget directly from Geometry Optimizer output.

    geometry = {
        'footpath_width': float,   # metres per side
        'cycle_lane_width': float, # 0 if none
        'green_buffer_width': float,
        'vehicle_lanes': int,
        'lane_width': float,
    }
    Returns a budget dict with line_items, totals, and per-km range.
    """
    RATES = {
        'metro': {
            'footpath_sqm':       850,    # ₹/sqm (CC paver, granite kerb)
            'cycle_track_sqm':    650,    # ₹/sqm (bituminous + marking)
            'road_resurfacing_sqm': 450,  # ₹/sqm (DBM + BC)
            'drainage_lm':       3200,    # ₹/linear metre (RCC pipe 900mm)
            'streetlight_per':  85000,    # ₹/pole (LED 90W, 30m spacing)
            'signage_lm':         180,    # ₹/linear metre
            'green_sqm':          420,    # ₹/sqm (trees + topsoil + gully)
        }
    }
    r = RATES.get(city_tier, RATES['metro'])
    L = street_length_m

    footpath_area = geometry.get('footpath_width', 1.5) * 2 * L
    cycle_area    = geometry.get('cycle_lane_width', 0) * 2 * L
    road_area     = geometry.get('vehicle_lanes', 4) * geometry.get('lane_width', 3.0) * L
    green_area    = geometry.get('green_buffer_width', 0) * 2 * L
    pole_count    = max(1, round(L / 30))

    materials = {
        'Footpath (CC paver, granite kerb, tactile)':  round(footpath_area * r['footpath_sqm']),
        'Cycle track (bituminous + green marking)':    round(cycle_area * r['cycle_track_sqm']),
        'Road resurfacing (DBM + BC)':                 round(road_area * r['road_resurfacing_sqm']),
        'Stormwater drainage (RCC 900mm pipe)':        round(L * r['drainage_lm']),
        'LED street lighting':                         round(pole_count * r['streetlight_per']),
        'Signage and road markings':                   round(L * r['signage_lm']),
        'Green buffer (trees, topsoil, gully drain)':  round(green_area * r['green_sqm']),
    }

    subtotal    = sum(materials.values())
    contingency = round(subtotal * 0.10)
    gst         = round((subtotal + contingency) * 0.18)
    total       = subtotal + contingency + gst

    per_km_low  = round(total / (L / 1000) * 0.85) if L > 0 else 0
    per_km_high = round(total / (L / 1000) * 1.15) if L > 0 else 0

    return {
        'line_items':   materials,
        'contingency':  contingency,
        'gst':          gst,
        'total':        total,
        'per_km_low':   per_km_low,
        'per_km_high':  per_km_high,
        'note':         'Class C Estimate ±25% · CPWD DSR 2023 · IRC schedules',
    }


# ─── FEATURE 3: Social ROI Calculator ────────────────────────────────────────

# NITI Aayog Health Technology Assessment Working Paper 2021
DALY_VALUE_INR = 250_000  # ₹2.5L per Disability-Adjusted Life Year

# MoRTH 2022: Bengaluru Urban pedestrian injury rate
BENGALURU_ACCIDENT_RATE_PER_KM = 3.34  # pedestrian injuries per km per year


def calculate_social_roi(
    before_danger: float,
    after_danger: float,
    street_length_km: float,
    total_cost_inr: float,
    infrastructure_life_years: int = 20,
) -> dict:
    """
    Calculate social return on investment for a street redesign.
    Methodology: NITI Aayog HTA 2021 · MoRTH 2022 · WHO Road Safety.
    """
    before_risk = before_danger / 10.0
    after_risk  = after_danger  / 10.0

    before_inj = BENGALURU_ACCIDENT_RATE_PER_KM * street_length_km * before_risk
    after_inj  = BENGALURU_ACCIDENT_RATE_PER_KM * street_length_km * after_risk

    injuries_prevented      = max(0.0, before_inj - after_inj)
    dalys_per_year          = injuries_prevented * 2.5          # WHO: 1 injury ≈ 2.5 DALYs
    economic_value_per_year = dalys_per_year * DALY_VALUE_INR
    total_economic_value    = economic_value_per_year * infrastructure_life_years

    roi_ratio = (total_economic_value / total_cost_inr) if total_cost_inr > 0 else 0.0

    return {
        'injuries_prevented_per_year':  round(injuries_prevented, 1),
        'dalys_prevented_per_year':     round(dalys_per_year, 1),
        'economic_value_per_year_inr':  round(economic_value_per_year),
        'total_economic_value_inr':     round(total_economic_value),
        'roi_ratio':                    round(roi_ratio, 1),
        'infrastructure_life_years':    infrastructure_life_years,
        'methodology': 'NITI Aayog HTA 2021 · MoRTH 2022 · WHO Road Safety',
    }

