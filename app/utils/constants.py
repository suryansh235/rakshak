"""
SafeSpace AI — Constants & Configuration Values
"""

# ── Risk Levels ──────────────────────────────────────
RISK_LEVEL_LOW = "low"
RISK_LEVEL_MEDIUM = "medium"
RISK_LEVEL_HIGH = "high"
RISK_LEVEL_CRITICAL = "critical"

# Risk score thresholds (0–100)
RISK_THRESHOLD_LOW = 25
RISK_THRESHOLD_MEDIUM = 50
RISK_THRESHOLD_HIGH = 75

# ── Time Periods ─────────────────────────────────────
TIME_PERIOD_NIGHT = "night"        # 20:00 – 05:59
TIME_PERIOD_EARLY_MORNING = "early_morning"  # 06:00 – 08:59
TIME_PERIOD_DAY = "day"            # 09:00 – 16:59
TIME_PERIOD_EVENING = "evening"    # 17:00 – 19:59

# Time-of-day risk weights (0.0 – 1.0)
TIME_RISK_WEIGHTS = {
    TIME_PERIOD_NIGHT: 0.9,
    TIME_PERIOD_EARLY_MORNING: 0.4,
    TIME_PERIOD_DAY: 0.1,
    TIME_PERIOD_EVENING: 0.5,
}

# ── Weather Risk Factors ─────────────────────────────
WEATHER_RISK_WEIGHTS = {
    "clear": 0.05,
    "clouds": 0.1,
    "drizzle": 0.2,
    "rain": 0.4,
    "thunderstorm": 0.7,
    "snow": 0.5,
    "mist": 0.4,
    "fog": 0.6,
    "haze": 0.3,
    "smoke": 0.5,
    "dust": 0.4,
    "tornado": 0.95,
}

# ── Crowd Density ────────────────────────────────────
CROWD_DENSITY_EMPTY = "empty"
CROWD_DENSITY_LOW = "low"
CROWD_DENSITY_MEDIUM = "medium"
CROWD_DENSITY_HIGH = "high"

CROWD_RISK_WEIGHTS = {
    CROWD_DENSITY_EMPTY: 0.8,
    CROWD_DENSITY_LOW: 0.5,
    CROWD_DENSITY_MEDIUM: 0.2,
    CROWD_DENSITY_HIGH: 0.1,
}

# ── Lighting Conditions ─────────────────────────────
LIGHTING_DARK = "dark"
LIGHTING_DIM = "dim"
LIGHTING_WELL_LIT = "well_lit"
LIGHTING_BRIGHT = "bright"

LIGHTING_RISK_WEIGHTS = {
    LIGHTING_DARK: 0.9,
    LIGHTING_DIM: 0.5,
    LIGHTING_WELL_LIT: 0.15,
    LIGHTING_BRIGHT: 0.05,
}

# ── Risk Score Component Weights ─────────────────────
# These weights determine how much each factor contributes to overall risk
COMPONENT_WEIGHTS = {
    "time_of_day": 0.15,
    "weather": 0.10,
    "crime_history": 0.30,
    "crowd_density": 0.15,
    "lighting": 0.15,
    "ai_prediction": 0.15,
}

# ── Alert Types ──────────────────────────────────────
ALERT_TYPE_ZONE_ENTRY = "zone_entry"
ALERT_TYPE_ROUTE_DEVIATION = "route_deviation"
ALERT_TYPE_HIGH_RISK = "high_risk"
ALERT_TYPE_WEATHER = "weather_warning"
ALERT_TYPE_EMERGENCY = "emergency"
ALERT_TYPE_SILENT = "silent_emergency"

ALERT_SEVERITY_INFO = "info"
ALERT_SEVERITY_WARNING = "warning"
ALERT_SEVERITY_CRITICAL = "critical"

# ── Safe Place Categories ────────────────────────────
SAFE_PLACE_CATEGORIES = [
    "police",
    "hospital",
    "fire_station",
    "pharmacy",
    "gas_station",
    "convenience_store",
    "shopping_mall",
    "subway_station",
    "train_station",
    "bus_station",
]

# Google Places type mapping
GOOGLE_PLACES_TYPES = {
    "police": "police",
    "hospital": "hospital",
    "fire_station": "fire_station",
    "pharmacy": "pharmacy",
    "gas_station": "gas_station",
    "convenience_store": "convenience_store",
    "shopping_mall": "shopping_mall",
    "subway_station": "subway_station",
    "train_station": "train_station",
    "bus_station": "bus_station",
}

# ── API Endpoints ────────────────────────────────────
GOOGLE_MAPS_DIRECTIONS_URL = "https://maps.googleapis.com/maps/api/directions/json"
GOOGLE_MAPS_GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
GOOGLE_MAPS_PLACES_URL = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
OPENWEATHER_CURRENT_URL = "https://api.openweathermap.org/data/2.5/weather"

# ── Defaults ─────────────────────────────────────────
DEFAULT_SEARCH_RADIUS_METERS = 1500
MAX_SAFE_PLACES_RESULTS = 10
ROUTE_DEVIATION_THRESHOLD_METERS = 200
SOS_ALERT_RADIUS_METERS = 5000

# ── Crime Types ──────────────────────────────────────
CRIME_TYPES = [
    "theft",
    "robbery",
    "assault",
    "burglary",
    "vandalism",
    "harassment",
    "fraud",
    "drug_offense",
    "vehicle_theft",
    "homicide",
]

CRIME_SEVERITY_WEIGHTS = {
    "theft": 0.3,
    "robbery": 0.7,
    "assault": 0.8,
    "burglary": 0.4,
    "vandalism": 0.2,
    "harassment": 0.5,
    "fraud": 0.1,
    "drug_offense": 0.4,
    "vehicle_theft": 0.3,
    "homicide": 1.0,
}
