"""
SafeSpace AI — Weather Service
Fetches weather data from OpenWeatherMap and calculates weather-based risk.
"""

import logging
from typing import Optional

import httpx

from app.config import settings
from app.utils.constants import OPENWEATHER_CURRENT_URL, WEATHER_RISK_WEIGHTS

logger = logging.getLogger(__name__)


async def get_weather_data(lat: float, lon: float) -> dict:
    """
    Fetch current weather data from OpenWeatherMap API.
    Falls back to default "clear" conditions if API key is missing or request fails.
    """
    if not settings.has_openweather:
        logger.debug("OpenWeather API key not set — returning default weather.")
        return _default_weather()

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                OPENWEATHER_CURRENT_URL,
                params={
                    "lat": lat,
                    "lon": lon,
                    "appid": settings.openweather_api_key,
                    "units": "metric",
                },
            )
            response.raise_for_status()
            data = response.json()

            weather_main = data.get("weather", [{}])[0].get("main", "Clear").lower()
            weather_desc = data.get("weather", [{}])[0].get("description", "clear sky")
            temp = data.get("main", {}).get("temp", 25.0)
            humidity = data.get("main", {}).get("humidity", 50)
            visibility = data.get("visibility", 10000)  # meters
            wind_speed = data.get("wind", {}).get("speed", 0.0)

            return {
                "condition": weather_main,
                "description": weather_desc,
                "temperature_c": temp,
                "humidity": humidity,
                "visibility_m": visibility,
                "visibility_km": round(visibility / 1000, 1),
                "wind_speed_ms": wind_speed,
                "raw": data,
            }

    except httpx.HTTPStatusError as e:
        logger.warning(f"OpenWeather API HTTP error: {e.response.status_code}")
    except httpx.RequestError as e:
        logger.warning(f"OpenWeather API request error: {e}")
    except Exception as e:
        logger.warning(f"OpenWeather unexpected error: {e}")

    return _default_weather()


def calculate_weather_risk(weather_data: dict) -> dict:
    """
    Convert weather conditions into a risk factor (0.0 – 1.0).
    Also considers visibility and wind speed.
    """
    condition = weather_data.get("condition", "clear").lower()
    visibility_km = weather_data.get("visibility_km", 10.0)
    wind_speed = weather_data.get("wind_speed_ms", 0.0)

    # Base risk from weather condition
    base_risk = WEATHER_RISK_WEIGHTS.get(condition, 0.1)

    # Visibility modifier — poor visibility increases risk
    if visibility_km < 1:
        vis_factor = 0.3
    elif visibility_km < 3:
        vis_factor = 0.15
    elif visibility_km < 5:
        vis_factor = 0.05
    else:
        vis_factor = 0.0

    # Wind modifier
    if wind_speed > 20:
        wind_factor = 0.2
    elif wind_speed > 10:
        wind_factor = 0.1
    else:
        wind_factor = 0.0

    total_risk = min(1.0, base_risk + vis_factor + wind_factor)

    return {
        "weather_risk": round(total_risk, 3),
        "condition": condition,
        "visibility_km": visibility_km,
        "description": _risk_description(total_risk, condition),
    }


def get_weather_code(condition: str) -> int:
    """Convert weather condition string to numeric code for ML model."""
    code_map = {
        "clear": 0,
        "clouds": 1,
        "drizzle": 2,
        "rain": 3,
        "mist": 3,
        "haze": 2,
        "fog": 4,
        "snow": 4,
        "thunderstorm": 5,
        "tornado": 5,
        "smoke": 3,
        "dust": 3,
    }
    return code_map.get(condition.lower(), 1)


def _default_weather() -> dict:
    """Default weather data when API is unavailable."""
    return {
        "condition": "clear",
        "description": "clear sky (default — API unavailable)",
        "temperature_c": 25.0,
        "humidity": 50,
        "visibility_m": 10000,
        "visibility_km": 10.0,
        "wind_speed_ms": 2.0,
        "raw": None,
    }


def _risk_description(risk: float, condition: str) -> str:
    """Human-readable description of weather risk."""
    if risk < 0.15:
        return f"Weather is clear and safe ({condition})."
    elif risk < 0.35:
        return f"Mild weather conditions ({condition}); slight caution advised."
    elif risk < 0.6:
        return f"Moderate weather risk ({condition}); reduced visibility or wet surfaces."
    else:
        return f"Severe weather conditions ({condition}); significant safety concern."
