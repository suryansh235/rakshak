"""
SafeSpace AI — Alert Routes
Endpoints for proactive alerts and zone entry warnings.
"""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional

from app.services.alert_service import (
    create_proactive_alert,
    send_zone_alert,
    get_user_alerts,
    evaluate_alert_need,
)
from app.utils.helpers import validate_coordinates

router = APIRouter(prefix="/api/alerts", tags=["Alerts"])


class CreateAlertRequest(BaseModel):
    user_id: str
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    alert_type: str = "high_risk"
    custom_message: Optional[str] = None


class ZoneEntryRequest(BaseModel):
    user_id: str
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class EvaluateAlertRequest(BaseModel):
    user_id: str
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    previous_risk_score: Optional[float] = None


@router.post("/create", response_model=dict)
async def create_alert(request: CreateAlertRequest):
    """
    Create a proactive safety alert for a user at a given location.

    The alert severity is automatically determined by the current risk score.
    """
    if not validate_coordinates(request.latitude, request.longitude):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid coordinates.",
        )

    alert = await create_proactive_alert(
        user_id=request.user_id,
        lat=request.latitude,
        lon=request.longitude,
        alert_type=request.alert_type,
        custom_message=request.custom_message,
    )

    return alert


@router.get("/{user_id}", response_model=list[dict])
async def get_alerts(user_id: str, active_only: bool = True):
    """
    Get all alerts for a user.

    By default returns only active (unacknowledged) alerts.
    Set active_only=false to get all historical alerts.
    """
    alerts = await get_user_alerts(user_id, active_only=active_only)
    return alerts


@router.post("/zone-entry", response_model=dict)
async def zone_entry_alert(request: ZoneEntryRequest):
    """
    Check if user is entering an unsafe zone and trigger an alert.

    This endpoint should be called continuously as the user moves.
    Alerts are only triggered when risk exceeds the medium threshold.
    """
    if not validate_coordinates(request.latitude, request.longitude):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid coordinates.",
        )

    result = await send_zone_alert(
        user_id=request.user_id,
        lat=request.latitude,
        lon=request.longitude,
    )

    return result


@router.post("/evaluate", response_model=dict)
async def evaluate_risk_alert(request: EvaluateAlertRequest):
    """
    Continuous risk evaluation endpoint.

    Compares current risk with previous risk score to decide
    whether a new alert should be sent. Prevents alert fatigue
    by only alerting on significant risk changes.
    """
    if not validate_coordinates(request.latitude, request.longitude):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid coordinates.",
        )

    result = await evaluate_alert_need(
        user_id=request.user_id,
        lat=request.latitude,
        lon=request.longitude,
        previous_risk_score=request.previous_risk_score,
    )

    return result
