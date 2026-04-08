"""
SafeSpace AI — Route Routes
Endpoints for safe routing, route comparison, and deviation detection.
"""

from fastapi import APIRouter, HTTPException, status

from app.models.location_model import (
    SafeRouteRequest,
    RouteCompareRequest,
    RouteDeviationRequest,
    RouteResponse,
    RouteDeviationResponse,
)
from app.services.routing_service import (
    get_safe_route,
    compare_routes,
    check_route_deviation,
)
from app.utils.helpers import validate_coordinates

router = APIRouter(prefix="/api/routes", tags=["Safe Routing"])


@router.post("/safe-route", response_model=RouteResponse)
async def calculate_safe_route(request: SafeRouteRequest):
    """
    Get the safest route between two points.

    Each route segment is scored for safety based on:
    - Crime history along the path
    - Lighting and crowd conditions
    - Time of day and weather

    Returns the route with step-by-step navigation and risk scores.
    """
    if not validate_coordinates(request.origin_lat, request.origin_lon):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid origin coordinates.",
        )
    if not validate_coordinates(request.destination_lat, request.destination_lon):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid destination coordinates.",
        )

    route = await get_safe_route(
        origin_lat=request.origin_lat,
        origin_lon=request.origin_lon,
        dest_lat=request.destination_lat,
        dest_lon=request.destination_lon,
        mode=request.mode,
        avoid_high_risk=request.avoid_high_risk,
    )

    return route


@router.post("/compare", response_model=list[RouteResponse])
async def compare_route_safety(request: RouteCompareRequest):
    """
    Compare multiple route alternatives ranked by safety.

    Returns routes sorted from safest to most risky, allowing
    the user to make an informed choice.
    """
    if not validate_coordinates(request.origin_lat, request.origin_lon):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid origin coordinates.",
        )
    if not validate_coordinates(request.destination_lat, request.destination_lon):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid destination coordinates.",
        )

    routes = await compare_routes(
        origin_lat=request.origin_lat,
        origin_lon=request.origin_lon,
        dest_lat=request.destination_lat,
        dest_lon=request.destination_lon,
        mode=request.mode,
    )

    return routes


@router.post("/deviation-check", response_model=RouteDeviationResponse)
async def check_deviation(request: RouteDeviationRequest):
    """
    Check if user has deviated from their planned safe route.

    If deviation is detected and the current area has elevated risk,
    an alert and reroute suggestion are provided.
    """
    if not validate_coordinates(request.current_lat, request.current_lon):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid current coordinates.",
        )

    result = await check_route_deviation(
        user_id=request.user_id,
        current_lat=request.current_lat,
        current_lon=request.current_lon,
        planned_route_id=request.planned_route_id,
        planned_waypoints=request.planned_waypoints,
    )

    return result
