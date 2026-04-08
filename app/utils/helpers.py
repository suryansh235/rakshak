"""
SafeSpace AI — Helper Utilities
Distance calculations, time analysis, coordinate validation.
"""

import math
from datetime import datetime
from typing import Tuple, Optional

from app.utils.constants import (
    TIME_PERIOD_NIGHT,
    TIME_PERIOD_EARLY_MORNING,
    TIME_PERIOD_DAY,
    TIME_PERIOD_EVENING,
    TIME_RISK_WEIGHTS,
)


def haversine_distance(
    lat1: float, lon1: float, lat2: float, lon2: float
) -> float:
    """
    Calculate the great-circle distance between two points
    on the Earth using the Haversine formula.

    Returns distance in meters.
    """
    R = 6_371_000  # Earth radius in meters

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


def get_time_period(hour: Optional[int] = None) -> str:
    """
    Determine the time period based on the hour of the day.
    If no hour is provided, uses the current hour.
    """
    if hour is None:
        hour = datetime.now().hour

    if 20 <= hour or hour < 6:
        return TIME_PERIOD_NIGHT
    elif 6 <= hour < 9:
        return TIME_PERIOD_EARLY_MORNING
    elif 9 <= hour < 17:
        return TIME_PERIOD_DAY
    else:
        return TIME_PERIOD_EVENING


def get_time_risk_factor(hour: Optional[int] = None) -> float:
    """
    Get the risk weight for the current time period.
    Returns a value between 0.0 and 1.0.
    """
    period = get_time_period(hour)
    return TIME_RISK_WEIGHTS.get(period, 0.3)


def validate_coordinates(lat: float, lon: float) -> bool:
    """Validate that latitude and longitude are within valid ranges."""
    return -90 <= lat <= 90 and -180 <= lon <= 180


def format_coordinates(lat: float, lon: float) -> str:
    """Format coordinates as a readable string."""
    return f"{lat:.6f},{lon:.6f}"


def normalize_score(value: float, min_val: float = 0, max_val: float = 100) -> float:
    """Clamp and normalize a value to the 0-100 range."""
    return max(min_val, min(max_val, value))


def calculate_weighted_score(factors: dict[str, float], weights: dict[str, float]) -> float:
    """
    Calculate a weighted score from factors and their weights.

    Args:
        factors: Dict of factor_name -> factor_value (0.0 to 1.0)
        weights: Dict of factor_name -> weight (should sum to ~1.0)

    Returns:
        Weighted score (0 to 100)
    """
    total = 0.0
    weight_sum = 0.0

    for key, weight in weights.items():
        if key in factors:
            total += factors[key] * weight * 100
            weight_sum += weight

    if weight_sum == 0:
        return 0.0

    return normalize_score(total / weight_sum * weight_sum)


def generate_unique_id() -> str:
    """Generate a unique identifier string."""
    import uuid
    return str(uuid.uuid4())


def point_in_radius(
    center_lat: float,
    center_lon: float,
    point_lat: float,
    point_lon: float,
    radius_meters: float,
) -> bool:
    """Check if a point is within a given radius of a center point."""
    distance = haversine_distance(center_lat, center_lon, point_lat, point_lon)
    return distance <= radius_meters


def interpolate_points(
    lat1: float, lon1: float, lat2: float, lon2: float, num_points: int = 5
) -> list[Tuple[float, float]]:
    """
    Generate intermediate points along a straight line between two coordinates.
    Useful for sampling risk along a route.
    """
    points = []
    for i in range(num_points + 1):
        fraction = i / num_points
        lat = lat1 + (lat2 - lat1) * fraction
        lon = lon1 + (lon2 - lon1) * fraction
        points.append((lat, lon))
    return points


def speed_from_positions(
    lat1: float, lon1: float, time1: datetime,
    lat2: float, lon2: float, time2: datetime,
) -> float:
    """
    Calculate speed in m/s between two positions at two timestamps.
    Returns 0.0 if timestamps are identical.
    """
    distance = haversine_distance(lat1, lon1, lat2, lon2)
    dt = abs((time2 - time1).total_seconds())
    if dt == 0:
        return 0.0
    return distance / dt


def is_running_speed(speed_ms: float) -> bool:
    """Check if speed indicates running / panic (> ~10 km/h)."""
    return speed_ms > 2.78  # ~10 km/h


def datetime_to_features(dt: Optional[datetime] = None) -> dict:
    """
    Extract ML-friendly features from a datetime object.
    """
    if dt is None:
        dt = datetime.now()

    return {
        "hour": dt.hour,
        "day_of_week": dt.weekday(),
        "is_weekend": 1 if dt.weekday() >= 5 else 0,
        "is_night": 1 if (dt.hour >= 20 or dt.hour < 6) else 0,
        "time_risk": get_time_risk_factor(dt.hour),
    }
