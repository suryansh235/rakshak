"""
SafeSpace AI — Safety Routes
Endpoints for risk scoring, heatmaps, and zone safety checks.
"""

from fastapi import APIRouter, HTTPException, status

from app.models.risk_model import (
    RiskInput,
    RiskScore,
    HeatmapRequest,
    ZoneCheckRequest,
    RiskHeatmapPoint,
    RiskZone,
)
from app.services.risk_service import (
    calculate_risk_score,
    get_risk_heatmap,
    get_zone_risk,
)
from app.utils.helpers import validate_coordinates

router = APIRouter(prefix="/api/safety", tags=["Safety & Risk"])


@router.post("/risk-score", response_model=RiskScore)
async def get_risk_score(input_data: RiskInput):
    """
    Calculate the dynamic risk score for a given location.

    The score (0–100) is computed from:
    - Time of day
    - Weather conditions
    - Crime history
    - Crowd density
    - Lighting conditions
    - AI model prediction

    Returns detailed factor breakdown and safety recommendation.
    """
    if not validate_coordinates(input_data.latitude, input_data.longitude):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid coordinates. Latitude must be -90 to 90, longitude -180 to 180.",
        )

    result = await calculate_risk_score(
        lat=input_data.latitude,
        lon=input_data.longitude,
        hour=input_data.hour,
        crowd_density=input_data.crowd_density,
        lighting=input_data.lighting,
        weather_condition=input_data.weather_condition,
        accelerometer_magnitude=input_data.accelerometer_magnitude,
        ambient_light_lux=input_data.ambient_light_lux,
    )

    return result


@router.post("/heatmap", response_model=list[RiskHeatmapPoint])
async def get_heatmap(request: HeatmapRequest):
    """
    Generate risk heatmap data for a geographic area.

    Returns a grid of latitude/longitude points with intensity values
    for visualization on a map.
    """
    if not validate_coordinates(request.center_lat, request.center_lon):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid center coordinates.",
        )

    heatmap = await get_risk_heatmap(
        center_lat=request.center_lat,
        center_lon=request.center_lon,
        radius_km=request.radius_km,
        grid_size=request.grid_size,
    )

    return heatmap


@router.post("/check-zone", response_model=RiskZone)
async def check_zone_safety(request: ZoneCheckRequest):
    """
    Check if a specific zone is safe.

    Returns the risk assessment for the area including crime statistics.
    """
    if not validate_coordinates(request.latitude, request.longitude):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid coordinates.",
        )

    zone = await get_zone_risk(
        lat=request.latitude,
        lon=request.longitude,
        radius_meters=request.radius_meters,
    )

    return zone
