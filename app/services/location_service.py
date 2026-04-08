"""
SafeSpace AI — Location Service
Manages location tracking, context collection, and movement anomaly detection.
"""

import logging
from datetime import datetime
from typing import Optional

from app.utils.firebase import create_document, get_document, query_documents
from app.utils.helpers import (
    haversine_distance,
    speed_from_positions,
    is_running_speed,
    generate_unique_id,
    validate_coordinates,
)
from app.models.user_model import UserLocationUpdate

logger = logging.getLogger(__name__)

# In-memory location history for quick access (per user)
_location_history: dict[str, list[dict]] = {}
MAX_HISTORY = 50


async def track_user_location(update: UserLocationUpdate) -> dict:
    """
    Store a location update and analyze movement patterns.
    Returns context about the user's current movement.
    """
    if not validate_coordinates(update.latitude, update.longitude):
        return {"error": "Invalid coordinates"}

    timestamp = update.timestamp or datetime.now().isoformat()

    location_record = {
        "user_id": update.user_id,
        "latitude": update.latitude,
        "longitude": update.longitude,
        "accuracy_meters": update.accuracy_meters,
        "speed_ms": update.speed_ms,
        "bearing": update.bearing,
        "timestamp": timestamp,
        "accelerometer_magnitude": update.accelerometer_magnitude,
        "ambient_light_lux": update.ambient_light_lux,
        "noise_level_db": update.noise_level_db,
    }

    # Save to Firebase/memory
    doc_id = generate_unique_id()
    await create_document("locations", doc_id, location_record)

    # Maintain in-memory history
    if update.user_id not in _location_history:
        _location_history[update.user_id] = []

    history = _location_history[update.user_id]
    history.append(location_record)
    if len(history) > MAX_HISTORY:
        history.pop(0)

    # Analyze movement
    movement = _analyze_movement(update.user_id)

    return {
        "location_id": doc_id,
        "timestamp": timestamp,
        "movement_analysis": movement,
    }


async def get_current_context(lat: float, lon: float) -> dict:
    """
    Build contextual information about a location.
    Combines reverse geocoding hints with environmental signals.
    """
    now = datetime.now()

    # Determine lighting based on time (simplified)
    hour = now.hour
    if hour >= 20 or hour < 6:
        estimated_lighting = "dark"
        lighting_code = 0
    elif hour >= 18 or hour < 7:
        estimated_lighting = "dim"
        lighting_code = 1
    elif hour >= 7 and hour < 18:
        estimated_lighting = "well_lit"
        lighting_code = 2
    else:
        estimated_lighting = "bright"
        lighting_code = 3

    return {
        "latitude": lat,
        "longitude": lon,
        "timestamp": now.isoformat(),
        "hour": hour,
        "day_of_week": now.weekday(),
        "is_weekend": 1 if now.weekday() >= 5 else 0,
        "estimated_lighting": estimated_lighting,
        "lighting_code": lighting_code,
    }


async def detect_anomaly(user_id: str) -> dict:
    """
    Detect movement anomalies:
    - Sudden running / panic speed
    - Sudden stop after movement
    - Shaking (high accelerometer)
    """
    history = _location_history.get(user_id, [])

    if len(history) < 2:
        return {"anomaly_detected": False, "type": None, "details": "Insufficient data"}

    latest = history[-1]
    previous = history[-2]

    anomalies = []

    # ── Speed anomaly (running / panic) ──────────────
    try:
        t1 = datetime.fromisoformat(previous["timestamp"])
        t2 = datetime.fromisoformat(latest["timestamp"])
        speed = speed_from_positions(
            previous["latitude"], previous["longitude"], t1,
            latest["latitude"], latest["longitude"], t2,
        )
        if is_running_speed(speed):
            anomalies.append({
                "type": "rapid_movement",
                "speed_ms": round(speed, 2),
                "description": "User appears to be running or in panic.",
            })
    except (ValueError, KeyError):
        pass

    # ── Sudden stop ──────────────────────────────────
    if len(history) >= 3:
        prev2 = history[-3]
        try:
            t0 = datetime.fromisoformat(prev2["timestamp"])
            t1 = datetime.fromisoformat(previous["timestamp"])
            t2 = datetime.fromisoformat(latest["timestamp"])

            speed_before = speed_from_positions(
                prev2["latitude"], prev2["longitude"], t0,
                previous["latitude"], previous["longitude"], t1,
            )
            speed_now = speed_from_positions(
                previous["latitude"], previous["longitude"], t1,
                latest["latitude"], latest["longitude"], t2,
            )
            if speed_before > 1.5 and speed_now < 0.2:
                anomalies.append({
                    "type": "sudden_stop",
                    "description": "User suddenly stopped moving.",
                })
        except (ValueError, KeyError):
            pass

    # ── Accelerometer anomaly ────────────────────────
    accel = latest.get("accelerometer_magnitude")
    if accel is not None and accel > 20:
        anomalies.append({
            "type": "device_shaking",
            "magnitude": accel,
            "description": "Device is being shaken vigorously — possible distress signal.",
        })

    return {
        "anomaly_detected": len(anomalies) > 0,
        "anomalies": anomalies,
        "total_anomalies": len(anomalies),
    }


def _analyze_movement(user_id: str) -> dict:
    """Analyze recent movement patterns for a user."""
    history = _location_history.get(user_id, [])

    if len(history) < 2:
        return {"status": "stationary", "speed_ms": 0, "points_tracked": len(history)}

    latest = history[-1]
    previous = history[-2]

    try:
        t1 = datetime.fromisoformat(previous["timestamp"])
        t2 = datetime.fromisoformat(latest["timestamp"])
        speed = speed_from_positions(
            previous["latitude"], previous["longitude"], t1,
            latest["latitude"], latest["longitude"], t2,
        )
        distance = haversine_distance(
            previous["latitude"], previous["longitude"],
            latest["latitude"], latest["longitude"],
        )

        if speed < 0.3:
            status = "stationary"
        elif speed < 1.5:
            status = "walking"
        elif speed < 4.0:
            status = "running"
        elif speed < 15.0:
            status = "cycling_or_vehicle"
        else:
            status = "fast_vehicle"

        return {
            "status": status,
            "speed_ms": round(speed, 2),
            "distance_from_last_m": round(distance, 1),
            "points_tracked": len(history),
            "is_running": is_running_speed(speed),
        }
    except (ValueError, KeyError):
        return {"status": "unknown", "speed_ms": 0, "points_tracked": len(history)}


async def get_user_location_history(user_id: str, limit: int = 20) -> list[dict]:
    """Retrieve recent location history for a user."""
    history = _location_history.get(user_id, [])
    return history[-limit:]
