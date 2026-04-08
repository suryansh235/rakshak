"""
SafeSpace AI — Places Service
Finds nearby safe locations (police, hospitals, etc.) using Google Places API.
"""

import logging
from typing import Optional

import httpx

from app.config import settings
from app.utils.constants import (
    GOOGLE_MAPS_PLACES_URL,
    GOOGLE_PLACES_TYPES,
    DEFAULT_SEARCH_RADIUS_METERS,
    MAX_SAFE_PLACES_RESULTS,
)
from app.utils.helpers import haversine_distance
from app.models.location_model import SafePlace

logger = logging.getLogger(__name__)


async def find_safe_places(
    lat: float,
    lon: float,
    place_types: list[str] | None = None,
    radius_meters: float = DEFAULT_SEARCH_RADIUS_METERS,
    max_results: int = MAX_SAFE_PLACES_RESULTS,
) -> list[SafePlace]:
    """
    Search for nearby safe places (police stations, hospitals, etc.).
    Falls back to mock data if Google Maps API key is unavailable.
    """
    if place_types is None:
        place_types = ["police", "hospital", "fire_station"]

    if not settings.has_google_maps:
        logger.debug("Google Maps API key not set — returning mock safe places.")
        return _mock_safe_places(lat, lon, place_types)

    all_places: list[SafePlace] = []

    async with httpx.AsyncClient(timeout=15.0) as client:
        for ptype in place_types:
            google_type = GOOGLE_PLACES_TYPES.get(ptype, ptype)
            try:
                response = await client.get(
                    GOOGLE_MAPS_PLACES_URL,
                    params={
                        "location": f"{lat},{lon}",
                        "radius": int(radius_meters),
                        "type": google_type,
                        "key": settings.google_maps_api_key,
                    },
                )
                response.raise_for_status()
                data = response.json()

                for result in data.get("results", [])[:max_results]:
                    location = result.get("geometry", {}).get("location", {})
                    place_lat = location.get("lat", 0)
                    place_lon = location.get("lng", 0)
                    distance = haversine_distance(lat, lon, place_lat, place_lon)

                    place = SafePlace(
                        name=result.get("name", "Unknown"),
                        place_type=ptype,
                        latitude=place_lat,
                        longitude=place_lon,
                        distance_meters=round(distance, 1),
                        address=result.get("vicinity", None),
                        is_open=result.get("opening_hours", {}).get("open_now"),
                        rating=result.get("rating"),
                    )
                    all_places.append(place)

            except httpx.HTTPStatusError as e:
                logger.warning(f"Google Places API error for '{ptype}': {e.response.status_code}")
            except httpx.RequestError as e:
                logger.warning(f"Google Places request error for '{ptype}': {e}")
            except Exception as e:
                logger.warning(f"Unexpected error searching '{ptype}': {e}")

    # Sort by distance
    all_places.sort(key=lambda p: p.distance_meters)
    return all_places[:max_results]


async def get_crowd_estimate(lat: float, lon: float) -> dict:
    """
    Estimate crowd density at a location based on nearby places data.
    Uses Google Places popularity data when available.
    Falls back to time-based heuristic.
    """
    if not settings.has_google_maps:
        return _estimate_crowd_by_time()

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                GOOGLE_MAPS_PLACES_URL,
                params={
                    "location": f"{lat},{lon}",
                    "radius": 200,
                    "key": settings.google_maps_api_key,
                },
            )
            response.raise_for_status()
            data = response.json()

            num_places = len(data.get("results", []))

            if num_places > 15:
                density = "high"
                density_code = 3
            elif num_places > 8:
                density = "medium"
                density_code = 2
            elif num_places > 3:
                density = "low"
                density_code = 1
            else:
                density = "empty"
                density_code = 0

            return {
                "crowd_density": density,
                "crowd_density_code": density_code,
                "nearby_places_count": num_places,
                "source": "google_places",
            }

    except Exception as e:
        logger.warning(f"Crowd estimation failed: {e}")
        return _estimate_crowd_by_time()


def _estimate_crowd_by_time() -> dict:
    """Fallback crowd estimation based on time of day."""
    from datetime import datetime
    hour = datetime.now().hour

    if 9 <= hour < 11 or 17 <= hour < 19:
        density, code = "high", 3
    elif 7 <= hour < 9 or 11 <= hour < 17 or 19 <= hour < 21:
        density, code = "medium", 2
    elif 6 <= hour < 7 or 21 <= hour < 23:
        density, code = "low", 1
    else:
        density, code = "empty", 0

    return {
        "crowd_density": density,
        "crowd_density_code": code,
        "nearby_places_count": None,
        "source": "time_heuristic",
    }


def _mock_safe_places(lat: float, lon: float, place_types: list[str]) -> list[SafePlace]:
    """Generate mock safe places for development/demo."""
    import random
    random.seed(42)

    mock = []
    type_names = {
        "police": ["Central Police Station", "City Police HQ", "Community Police Post"],
        "hospital": ["City General Hospital", "SafeCare Medical Center", "Emergency Clinic"],
        "fire_station": ["Fire Station #1", "Central Fire & Rescue"],
        "pharmacy": ["24hr Pharmacy Plus", "MedStore Pharmacy"],
        "gas_station": ["PetroStop Gas Station", "FuelPoint"],
    }

    for ptype in place_types:
        names = type_names.get(ptype, [f"{ptype.title()} Location"])
        for name in names:
            offset_lat = random.uniform(-0.01, 0.01)
            offset_lon = random.uniform(-0.01, 0.01)
            place_lat = lat + offset_lat
            place_lon = lon + offset_lon
            dist = haversine_distance(lat, lon, place_lat, place_lon)

            mock.append(SafePlace(
                name=name,
                place_type=ptype,
                latitude=round(place_lat, 6),
                longitude=round(place_lon, 6),
                distance_meters=round(dist, 1),
                address=f"Mock Address, Sector {random.randint(1,50)}",
                is_open=True,
                rating=round(random.uniform(3.5, 4.8), 1),
            ))

    mock.sort(key=lambda p: p.distance_meters)
    return mock
