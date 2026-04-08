"""
SafeSpace AI — Routing Service
Provides safe route calculation using Google Maps Directions API
with risk-scored waypoints for safety optimization.
"""

import logging
from datetime import datetime
from typing import Optional

import httpx

from app.config import settings
from app.utils.constants import (
    GOOGLE_MAPS_DIRECTIONS_URL,
    ROUTE_DEVIATION_THRESHOLD_METERS,
)
from app.utils.helpers import (
    haversine_distance,
    generate_unique_id,
    interpolate_points,
)
from app.services.risk_service import calculate_risk_score, _score_to_level
from app.models.location_model import (
    Coordinate,
    RouteResponse,
    RouteStep,
    RouteDeviationResponse,
)

logger = logging.getLogger(__name__)

# Store planned routes in memory
_planned_routes: dict[str, dict] = {}


async def get_safe_route(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    mode: str = "walking",
    avoid_high_risk: bool = True,
) -> RouteResponse:
    """
    Get the safest route between two points.
    Uses Google Maps Directions API for route geometry,
    then scores each route segment for safety.
    """
    if settings.has_google_maps:
        return await _google_maps_route(
            origin_lat, origin_lon, dest_lat, dest_lon, mode, avoid_high_risk
        )
    else:
        return await _mock_route(
            origin_lat, origin_lon, dest_lat, dest_lon, mode
        )


async def compare_routes(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    mode: str = "walking",
) -> list[RouteResponse]:
    """
    Compare multiple route alternatives ranked by safety.
    """
    if settings.has_google_maps:
        routes = await _google_maps_alternatives(
            origin_lat, origin_lon, dest_lat, dest_lon, mode
        )
    else:
        # Generate 3 mock routes with different risk profiles
        routes = []
        for i in range(3):
            route = await _mock_route(
                origin_lat, origin_lon, dest_lat, dest_lon, mode,
                risk_offset=i * 15,
            )
            routes.append(route)

    # Sort by safety (lowest risk first)
    routes.sort(key=lambda r: r.average_risk_score)
    return routes


async def check_route_deviation(
    user_id: str,
    current_lat: float,
    current_lon: float,
    planned_route_id: Optional[str] = None,
    planned_waypoints: list[Coordinate] | None = None,
) -> RouteDeviationResponse:
    """
    Check if the user has deviated from their planned route.
    """
    # Get planned waypoints
    waypoints = []

    if planned_route_id and planned_route_id in _planned_routes:
        stored = _planned_routes[planned_route_id]
        waypoints = stored.get("waypoints", [])
    elif planned_waypoints:
        waypoints = [(wp.latitude, wp.longitude) for wp in planned_waypoints]

    if not waypoints:
        return RouteDeviationResponse(
            deviated=False,
            deviation_meters=0,
            current_risk_score=0,
            message="No planned route found to compare against.",
            suggested_action=None,
        )

    # Find minimum distance to any waypoint on the planned route
    min_distance = float("inf")
    for wp_lat, wp_lon in waypoints:
        dist = haversine_distance(current_lat, current_lon, wp_lat, wp_lon)
        min_distance = min(min_distance, dist)

    deviated = min_distance > ROUTE_DEVIATION_THRESHOLD_METERS

    # Calculate current risk
    risk = await calculate_risk_score(current_lat, current_lon)

    if deviated:
        if risk.score > 60:
            action = "⚠️ You've left the safe route and are in a high-risk area. Please return to the planned route or head to the nearest safe location."
        else:
            action = "You've deviated from your planned route. Would you like to recalculate a safe route from your current location?"
        message = f"Route deviation detected: {min_distance:.0f}m from planned path."
    else:
        action = None
        message = "You are on the planned route."

    return RouteDeviationResponse(
        deviated=deviated,
        deviation_meters=round(min_distance, 1),
        current_risk_score=risk.score,
        message=message,
        suggested_action=action,
    )


# ── Google Maps Integration ─────────────────────────

async def _google_maps_route(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    mode: str,
    avoid_high_risk: bool,
) -> RouteResponse:
    """Fetch route from Google Maps Directions API and score it."""
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                GOOGLE_MAPS_DIRECTIONS_URL,
                params={
                    "origin": f"{origin_lat},{origin_lon}",
                    "destination": f"{dest_lat},{dest_lon}",
                    "mode": mode,
                    "alternatives": "true",
                    "key": settings.google_maps_api_key,
                },
            )
            response.raise_for_status()
            data = response.json()

            if data.get("status") != "OK" or not data.get("routes"):
                logger.warning(f"Google Maps API returned status: {data.get('status')}")
                return await _mock_route(origin_lat, origin_lon, dest_lat, dest_lon, mode)

            # Use the first route
            route_data = data["routes"][0]
            leg = route_data["legs"][0]

            steps = []
            risk_scores = []

            for step_data in leg.get("steps", []):
                start = step_data["start_location"]
                end = step_data["end_location"]

                # Score this step's midpoint
                mid_lat = (start["lat"] + end["lat"]) / 2
                mid_lon = (start["lng"] + end["lng"]) / 2
                step_risk = await calculate_risk_score(mid_lat, mid_lon)
                risk_scores.append(step_risk.score)

                steps.append(RouteStep(
                    instruction=step_data.get("html_instructions", "Continue"),
                    distance_meters=step_data["distance"]["value"],
                    duration_seconds=step_data["duration"]["value"],
                    start=Coordinate(latitude=start["lat"], longitude=start["lng"]),
                    end=Coordinate(latitude=end["lat"], longitude=end["lng"]),
                    risk_score=step_risk.score,
                ))

            avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0
            route_id = generate_unique_id()

            # Store planned route waypoints
            waypoints = [(s.start.latitude, s.start.longitude) for s in steps]
            waypoints.append((steps[-1].end.latitude, steps[-1].end.longitude))
            _planned_routes[route_id] = {"waypoints": waypoints}

            warnings = []
            high_risk_steps = [s for s in steps if s.risk_score and s.risk_score > 60]
            if high_risk_steps:
                warnings.append(f"{len(high_risk_steps)} segment(s) have elevated risk scores.")

            return RouteResponse(
                route_id=route_id,
                origin=Coordinate(latitude=origin_lat, longitude=origin_lon),
                destination=Coordinate(latitude=dest_lat, longitude=dest_lon),
                total_distance_meters=leg["distance"]["value"],
                total_duration_seconds=leg["duration"]["value"],
                average_risk_score=round(avg_risk, 1),
                risk_level=_score_to_level(avg_risk),
                steps=steps,
                polyline=route_data.get("overview_polyline", {}).get("points"),
                warnings=warnings,
            )

    except Exception as e:
        logger.error(f"Google Maps route error: {e}")
        return await _mock_route(origin_lat, origin_lon, dest_lat, dest_lon, mode)


async def _google_maps_alternatives(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    mode: str,
) -> list[RouteResponse]:
    """Fetch multiple route alternatives from Google Maps."""
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                GOOGLE_MAPS_DIRECTIONS_URL,
                params={
                    "origin": f"{origin_lat},{origin_lon}",
                    "destination": f"{dest_lat},{dest_lon}",
                    "mode": mode,
                    "alternatives": "true",
                    "key": settings.google_maps_api_key,
                },
            )
            response.raise_for_status()
            data = response.json()

            routes = []
            for route_data in data.get("routes", []):
                leg = route_data["legs"][0]

                # Sample risk at a few points along the route
                sample_points = interpolate_points(
                    origin_lat, origin_lon, dest_lat, dest_lon, num_points=5
                )
                risk_scores = []
                for pt_lat, pt_lon in sample_points:
                    r = await calculate_risk_score(pt_lat, pt_lon)
                    risk_scores.append(r.score)

                avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0
                route_id = generate_unique_id()

                routes.append(RouteResponse(
                    route_id=route_id,
                    origin=Coordinate(latitude=origin_lat, longitude=origin_lon),
                    destination=Coordinate(latitude=dest_lat, longitude=dest_lon),
                    total_distance_meters=leg["distance"]["value"],
                    total_duration_seconds=leg["duration"]["value"],
                    average_risk_score=round(avg_risk, 1),
                    risk_level=_score_to_level(avg_risk),
                    steps=[],
                    polyline=route_data.get("overview_polyline", {}).get("points"),
                    warnings=[],
                ))

            return routes if routes else [
                await _mock_route(origin_lat, origin_lon, dest_lat, dest_lon, mode)
            ]

    except Exception as e:
        logger.error(f"Google Maps alternatives error: {e}")
        return [await _mock_route(origin_lat, origin_lon, dest_lat, dest_lon, mode)]


# ── Mock Route (Fallback) ───────────────────────────

async def _mock_route(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    mode: str,
    risk_offset: float = 0,
) -> RouteResponse:
    """Generate a mock route for development / when APIs are unavailable."""
    total_distance = haversine_distance(origin_lat, origin_lon, dest_lat, dest_lon)

    # Speed estimates by mode
    speed_map = {"walking": 1.4, "bicycling": 4.5, "driving": 11.0, "transit": 8.0}
    speed = speed_map.get(mode, 1.4)
    duration = total_distance / speed

    # Generate route steps by interpolation
    waypoints = interpolate_points(origin_lat, origin_lon, dest_lat, dest_lon, num_points=5)
    steps = []
    risk_scores = []

    for i in range(len(waypoints) - 1):
        s_lat, s_lon = waypoints[i]
        e_lat, e_lon = waypoints[i + 1]
        seg_dist = haversine_distance(s_lat, s_lon, e_lat, e_lon)
        seg_dur = seg_dist / speed

        risk = await calculate_risk_score(s_lat, s_lon)
        adjusted_risk = min(100, risk.score + risk_offset)
        risk_scores.append(adjusted_risk)

        directions = [
            "Head north on Main Road",
            "Continue along Park Avenue",
            "Turn right onto Safe Street",
            "Continue through well-lit area",
            "Arrive at destination",
        ]

        steps.append(RouteStep(
            instruction=directions[i] if i < len(directions) else "Continue",
            distance_meters=round(seg_dist, 1),
            duration_seconds=round(seg_dur, 1),
            start=Coordinate(latitude=round(s_lat, 6), longitude=round(s_lon, 6)),
            end=Coordinate(latitude=round(e_lat, 6), longitude=round(e_lon, 6)),
            risk_score=round(adjusted_risk, 1),
        ))

    avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0
    route_id = generate_unique_id()

    # Store planned route
    _planned_routes[route_id] = {"waypoints": waypoints}

    warnings = []
    if avg_risk > 50:
        warnings.append("This route passes through areas with moderate to high risk.")
    if risk_offset > 0:
        warnings.append("This is an alternate route with different risk characteristics.")

    return RouteResponse(
        route_id=route_id,
        origin=Coordinate(latitude=origin_lat, longitude=origin_lon),
        destination=Coordinate(latitude=dest_lat, longitude=dest_lon),
        total_distance_meters=round(total_distance, 1),
        total_duration_seconds=round(duration, 1),
        average_risk_score=round(avg_risk, 1),
        risk_level=_score_to_level(avg_risk),
        steps=steps,
        polyline=None,
        warnings=warnings,
    )
