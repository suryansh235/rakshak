"""
SafeSpace AI — Risk Service
Core risk scoring engine that combines multiple contextual inputs
into a dynamic 0–100 risk score.
"""

import logging
from datetime import datetime
from typing import Optional

import pandas as pd
import numpy as np
from pathlib import Path

from app.utils.constants import (
    COMPONENT_WEIGHTS,
    CROWD_RISK_WEIGHTS,
    LIGHTING_RISK_WEIGHTS,
    CRIME_SEVERITY_WEIGHTS,
    RISK_LEVEL_LOW,
    RISK_LEVEL_MEDIUM,
    RISK_LEVEL_HIGH,
    RISK_LEVEL_CRITICAL,
    RISK_THRESHOLD_LOW,
    RISK_THRESHOLD_MEDIUM,
    RISK_THRESHOLD_HIGH,
)
from app.utils.helpers import (
    get_time_risk_factor,
    normalize_score,
    haversine_distance,
    point_in_radius,
    datetime_to_features,
    interpolate_points,
)
from app.services.weather_service import get_weather_data, calculate_weather_risk, get_weather_code
from app.services.places_service import get_crowd_estimate
from app.ai.predictor import get_ai_risk_factor
from app.models.risk_model import RiskScore, RiskFactor, RiskHeatmapPoint, RiskZone

logger = logging.getLogger(__name__)

# ── Crime Data Cache ─────────────────────────────────
_crime_data: Optional[pd.DataFrame] = None
DATA_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "crime_dataset.csv"


def _load_crime_data() -> pd.DataFrame:
    """Load crime dataset for location-based risk lookup."""
    global _crime_data
    if _crime_data is not None:
        return _crime_data

    if DATA_PATH.exists():
        _crime_data = pd.read_csv(DATA_PATH)
        logger.info(f"Crime dataset loaded: {len(_crime_data)} records")
    else:
        logger.warning("Crime dataset not found — crime risk will use defaults.")
        _crime_data = pd.DataFrame()

    return _crime_data


def _get_crime_risk_for_location(lat: float, lon: float, radius_m: float = 1000) -> dict:
    """
    Calculate crime-based risk for a location by querying nearby crime records.
    """
    df = _load_crime_data()

    if df.empty:
        return {"crime_risk": 0.3, "crime_count": 0, "top_types": [], "avg_severity": 3}

    # Filter crimes near the location
    df["distance"] = df.apply(
        lambda row: haversine_distance(lat, lon, row["latitude"], row["longitude"]),
        axis=1,
    )
    nearby = df[df["distance"] <= radius_m]

    if nearby.empty:
        return {"crime_risk": 0.1, "crime_count": 0, "top_types": [], "avg_severity": 1}

    crime_count = len(nearby)
    avg_severity = nearby["severity"].mean() / 10.0  # Normalize to 0–1
    top_types = nearby["crime_type"].value_counts().head(3).index.tolist()

    # Score: more crimes + higher severity = higher risk
    density_factor = min(1.0, crime_count / 50)  # Normalize by expected max
    crime_risk = (density_factor * 0.6) + (avg_severity * 0.4)
    crime_risk = min(1.0, crime_risk)

    return {
        "crime_risk": round(crime_risk, 3),
        "crime_count": crime_count,
        "top_types": top_types,
        "avg_severity": round(avg_severity * 10, 1),
    }


async def calculate_risk_score(
    lat: float,
    lon: float,
    hour: Optional[int] = None,
    crowd_density: Optional[str] = None,
    lighting: Optional[str] = None,
    weather_condition: Optional[str] = None,
    accelerometer_magnitude: Optional[float] = None,
    ambient_light_lux: Optional[float] = None,
) -> RiskScore:
    """
    Calculate a comprehensive risk score (0–100) by combining:
    1. Time of day
    2. Weather conditions
    3. Crime history at location
    4. Crowd density
    5. Lighting conditions
    6. AI model prediction
    """
    now = datetime.now()
    if hour is None:
        hour = now.hour

    # ── 1. Time of day risk ──────────────────────────
    time_risk = get_time_risk_factor(hour)

    # ── 2. Weather risk ──────────────────────────────
    weather_data = await get_weather_data(lat, lon)
    weather_result = calculate_weather_risk(weather_data)
    weather_risk = weather_result["weather_risk"]

    # ── 3. Crime history risk ────────────────────────
    crime_result = _get_crime_risk_for_location(lat, lon)
    crime_risk = crime_result["crime_risk"]

    # ── 4. Crowd density risk ────────────────────────
    if crowd_density:
        crowd_risk = CROWD_RISK_WEIGHTS.get(crowd_density, 0.3)
    else:
        crowd_estimate = await get_crowd_estimate(lat, lon)
        crowd_density = crowd_estimate["crowd_density"]
        crowd_risk = CROWD_RISK_WEIGHTS.get(crowd_density, 0.3)

    # ── 5. Lighting risk ─────────────────────────────
    if lighting:
        lighting_risk = LIGHTING_RISK_WEIGHTS.get(lighting, 0.3)
    elif ambient_light_lux is not None:
        if ambient_light_lux < 10:
            lighting = "dark"
        elif ambient_light_lux < 100:
            lighting = "dim"
        elif ambient_light_lux < 1000:
            lighting = "well_lit"
        else:
            lighting = "bright"
        lighting_risk = LIGHTING_RISK_WEIGHTS.get(lighting, 0.3)
    else:
        # Estimate from time
        if hour >= 20 or hour < 6:
            lighting, lighting_risk = "dark", 0.9
        elif hour >= 18 or hour < 7:
            lighting, lighting_risk = "dim", 0.5
        else:
            lighting, lighting_risk = "well_lit", 0.15

    # ── 6. AI prediction risk ────────────────────────
    crowd_code = {"empty": 0, "low": 1, "medium": 2, "high": 3}.get(crowd_density, 1)
    lighting_code = {"dark": 0, "dim": 1, "well_lit": 2, "bright": 3}.get(lighting, 2)
    weather_code = get_weather_code(weather_data.get("condition", "clear"))

    ai_risk = get_ai_risk_factor(
        hour=hour,
        crowd_density=crowd_code,
        lighting=lighting_code,
        weather_code=weather_code,
        severity=int(crime_result["avg_severity"]),
    )

    # ── Combine factors ──────────────────────────────
    factors_dict = {
        "time_of_day": time_risk,
        "weather": weather_risk,
        "crime_history": crime_risk,
        "crowd_density": crowd_risk,
        "lighting": lighting_risk,
        "ai_prediction": ai_risk,
    }

    # Weighted sum
    total_score = 0.0
    for key, weight in COMPONENT_WEIGHTS.items():
        total_score += factors_dict.get(key, 0) * weight * 100

    total_score = normalize_score(total_score)

    # Accelerometer boost (panic detection)
    if accelerometer_magnitude is not None and accelerometer_magnitude > 15:
        panic_boost = min(15, (accelerometer_magnitude - 15) * 2)
        total_score = normalize_score(total_score + panic_boost)

    # Determine risk level
    risk_level = _score_to_level(total_score)

    # Build factor breakdown
    factors = [
        RiskFactor(
            name="Time of Day",
            value=round(time_risk, 3),
            weight=COMPONENT_WEIGHTS["time_of_day"],
            description=f"Hour {hour}:00 — {'nighttime increases risk' if time_risk > 0.5 else 'daytime is safer'}",
        ),
        RiskFactor(
            name="Weather",
            value=round(weather_risk, 3),
            weight=COMPONENT_WEIGHTS["weather"],
            description=weather_result["description"],
        ),
        RiskFactor(
            name="Crime History",
            value=round(crime_risk, 3),
            weight=COMPONENT_WEIGHTS["crime_history"],
            description=f"{crime_result['crime_count']} crimes nearby; top: {', '.join(crime_result['top_types'][:2]) or 'none'}",
        ),
        RiskFactor(
            name="Crowd Density",
            value=round(crowd_risk, 3),
            weight=COMPONENT_WEIGHTS["crowd_density"],
            description=f"Crowd level: {crowd_density} — {'low crowd increases risk' if crowd_risk > 0.4 else 'crowded areas are safer'}",
        ),
        RiskFactor(
            name="Lighting",
            value=round(lighting_risk, 3),
            weight=COMPONENT_WEIGHTS["lighting"],
            description=f"Lighting: {lighting} — {'poor lighting is risky' if lighting_risk > 0.4 else 'well-lit area'}",
        ),
        RiskFactor(
            name="AI Prediction",
            value=round(ai_risk, 3),
            weight=COMPONENT_WEIGHTS["ai_prediction"],
            description=f"ML model risk assessment",
        ),
    ]

    recommendation = _generate_recommendation(total_score, risk_level, factors_dict)

    return RiskScore(
        score=round(total_score, 1),
        level=risk_level,
        factors=factors,
        recommendation=recommendation,
        latitude=lat,
        longitude=lon,
        timestamp=now.isoformat(),
    )


async def get_zone_risk(lat: float, lon: float, radius_meters: float = 500) -> RiskZone:
    """Assess risk for a geographic zone."""
    crime_result = _get_crime_risk_for_location(lat, lon, radius_m=radius_meters)
    risk_score_obj = await calculate_risk_score(lat, lon)

    return RiskZone(
        center_lat=lat,
        center_lon=lon,
        radius_meters=radius_meters,
        risk_score=risk_score_obj.score,
        risk_level=risk_score_obj.level,
        crime_count=crime_result["crime_count"],
        top_crime_types=crime_result["top_types"],
    )


async def get_risk_heatmap(
    center_lat: float,
    center_lon: float,
    radius_km: float = 2.0,
    grid_size: int = 10,
) -> list[RiskHeatmapPoint]:
    """
    Generate a grid of risk-scored points for heatmap visualization.
    """
    points = []
    step = (radius_km * 2) / grid_size
    start_lat = center_lat - (radius_km / 111.0)  # approx degrees per km
    start_lon = center_lon - (radius_km / (111.0 * abs(np.cos(np.radians(center_lat)))))

    for i in range(grid_size):
        for j in range(grid_size):
            lat = start_lat + (i * step / 111.0)
            lon = start_lon + (j * step / (111.0 * abs(np.cos(np.radians(center_lat)))))

            # Quick crime-only risk for heatmap performance
            crime_result = _get_crime_risk_for_location(lat, lon, radius_m=500)
            time_risk = get_time_risk_factor()

            intensity = min(1.0, (crime_result["crime_risk"] * 0.6) + (time_risk * 0.4))

            points.append(RiskHeatmapPoint(
                latitude=round(lat, 6),
                longitude=round(lon, 6),
                intensity=round(intensity, 3),
            ))

    return points


def _score_to_level(score: float) -> str:
    """Convert numeric score to risk level string."""
    if score < RISK_THRESHOLD_LOW:
        return RISK_LEVEL_LOW
    elif score < RISK_THRESHOLD_MEDIUM:
        return RISK_LEVEL_MEDIUM
    elif score < RISK_THRESHOLD_HIGH:
        return RISK_LEVEL_HIGH
    else:
        return RISK_LEVEL_CRITICAL


def _generate_recommendation(score: float, level: str, factors: dict) -> str:
    """Generate a human-readable safety recommendation."""
    if level == RISK_LEVEL_LOW:
        return "Area appears safe. Continue with normal awareness."

    recommendations = []

    if level == RISK_LEVEL_CRITICAL:
        recommendations.append("⚠️ HIGH ALERT: Consider leaving this area immediately.")

    if factors.get("crime_history", 0) > 0.6:
        recommendations.append("This area has elevated crime activity — stay vigilant.")

    if factors.get("lighting", 0) > 0.5:
        recommendations.append("Lighting is poor — stick to well-lit main roads.")

    if factors.get("crowd_density", 0) > 0.5:
        recommendations.append("Low crowd density — avoid isolated areas.")

    if factors.get("weather", 0) > 0.4:
        recommendations.append("Weather conditions reduce visibility — be extra cautious.")

    if factors.get("time_of_day", 0) > 0.5:
        recommendations.append("Nighttime travel — consider using a safer route.")

    if not recommendations:
        recommendations.append("Moderate risk detected — maintain heightened awareness.")

    return " ".join(recommendations)
