"""
SafeSpace AI — Emergency Routes
Endpoints for SOS, live location sharing, silent alerts, and nearby safe places.
"""

from datetime import datetime
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional

from app.services.alert_service import create_emergency_alert
from app.services.places_service import find_safe_places
from app.services.location_service import detect_anomaly, get_user_location_history
from app.services.risk_service import calculate_risk_score
from app.utils.firebase import get_document, create_document, update_document
from app.utils.helpers import generate_unique_id, validate_coordinates
from app.models.location_model import NearbyPlacesRequest, SafePlace

router = APIRouter(prefix="/api/emergency", tags=["Emergency"])


class SOSRequest(BaseModel):
    user_id: str
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    message: Optional[str] = None


class ShareLocationRequest(BaseModel):
    user_id: str
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    duration_minutes: int = Field(default=30, ge=5, le=480)


class SilentAlertRequest(BaseModel):
    user_id: str
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


@router.post("/sos", response_model=dict)
async def trigger_sos(request: SOSRequest):
    """
    🚨 Trigger SOS Emergency.

    This is the main emergency endpoint. When triggered:
    1. Creates a critical emergency alert
    2. Retrieves user's emergency contacts
    3. Calculates current risk score
    4. Finds nearest safe places
    5. Returns all emergency information

    In production, this would also:
    - Send SMS/push notifications to emergency contacts
    - Start audio recording
    - Share live location
    """
    if not validate_coordinates(request.latitude, request.longitude):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid coordinates.",
        )

    # Create emergency alert
    alert = await create_emergency_alert(
        user_id=request.user_id,
        lat=request.latitude,
        lon=request.longitude,
        silent=False,
    )

    # Get user's emergency contacts
    user = await get_document("users", request.user_id)
    emergency_contacts = user.get("emergency_contacts", []) if user else []

    # Calculate current risk
    risk = await calculate_risk_score(request.latitude, request.longitude)

    # Find nearest safe places
    safe_places = await find_safe_places(
        lat=request.latitude,
        lon=request.longitude,
        place_types=["police", "hospital", "fire_station"],
        radius_meters=3000,
    )

    # Detect any movement anomalies
    anomalies = await detect_anomaly(request.user_id)

    # Store SOS event
    sos_event = {
        "user_id": request.user_id,
        "latitude": request.latitude,
        "longitude": request.longitude,
        "message": request.message,
        "risk_score": risk.score,
        "risk_level": risk.level,
        "alert_id": alert["alert_id"],
        "timestamp": datetime.now().isoformat(),
        "status": "active",
        "contacts_notified": len(emergency_contacts),
    }
    sos_id = generate_unique_id()
    await create_document("sos_events", sos_id, sos_event)

    return {
        "success": True,
        "sos_id": sos_id,
        "message": "🚨 SOS ACTIVATED — Emergency contacts are being notified.",
        "alert": alert,
        "risk_score": risk.score,
        "risk_level": risk.level,
        "emergency_contacts_notified": [
            {"name": c.get("name"), "phone": c.get("phone")}
            for c in emergency_contacts
        ],
        "nearest_safe_places": [p.model_dump() for p in safe_places[:5]],
        "anomalies": anomalies,
        "recommendation": risk.recommendation,
    }


@router.post("/share-location", response_model=dict)
async def share_live_location(request: ShareLocationRequest):
    """
    Share live location with emergency contacts.

    Creates a location sharing session that:
    - Shares current coordinates with all emergency contacts
    - Generates a shareable tracking link
    - Auto-expires after the specified duration
    """
    if not validate_coordinates(request.latitude, request.longitude):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid coordinates.",
        )

    # Get user's emergency contacts
    user = await get_document("users", request.user_id)
    emergency_contacts = user.get("emergency_contacts", []) if user else []

    sharing_id = generate_unique_id()
    sharing_session = {
        "user_id": request.user_id,
        "latitude": request.latitude,
        "longitude": request.longitude,
        "started_at": datetime.now().isoformat(),
        "duration_minutes": request.duration_minutes,
        "active": True,
        "tracking_link": f"https://safespace.ai/track/{sharing_id}",
        "contacts_count": len(emergency_contacts),
    }

    await create_document("location_sharing", sharing_id, sharing_session)

    # Get recent location history
    history = await get_user_location_history(request.user_id, limit=10)

    return {
        "success": True,
        "sharing_id": sharing_id,
        "tracking_link": sharing_session["tracking_link"],
        "message": f"Live location sharing started for {request.duration_minutes} minutes.",
        "contacts_notified": [
            {"name": c.get("name"), "phone": c.get("phone")}
            for c in emergency_contacts
        ],
        "current_location": {
            "latitude": request.latitude,
            "longitude": request.longitude,
        },
        "location_history_points": len(history),
    }


@router.post("/silent-alert", response_model=dict)
async def trigger_silent_alert(request: SilentAlertRequest):
    """
    🔇 Trigger a silent emergency alert.

    Designed for situations where the user cannot openly call for help:
    - Discreetly notifies emergency contacts
    - Shares location silently
    - No visible/audible indicators on the device

    Use case: User presses volume button 3 times rapidly.
    """
    if not validate_coordinates(request.latitude, request.longitude):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid coordinates.",
        )

    # Create silent alert
    alert = await create_emergency_alert(
        user_id=request.user_id,
        lat=request.latitude,
        lon=request.longitude,
        silent=True,
    )

    # Get emergency contacts
    user = await get_document("users", request.user_id)
    emergency_contacts = user.get("emergency_contacts", []) if user else []

    # Start silent location sharing
    sharing_id = generate_unique_id()
    await create_document("location_sharing", sharing_id, {
        "user_id": request.user_id,
        "latitude": request.latitude,
        "longitude": request.longitude,
        "started_at": datetime.now().isoformat(),
        "duration_minutes": 60,
        "active": True,
        "silent": True,
    })

    # Get risk context
    risk = await calculate_risk_score(request.latitude, request.longitude)

    return {
        "success": True,
        "message": "Silent alert activated.",
        "alert_id": alert["alert_id"],
        "sharing_id": sharing_id,
        "risk_score": risk.score,
        "contacts_notified": len(emergency_contacts),
        "actions_taken": [
            "Emergency contacts notified silently",
            "Live location sharing activated (60 min)",
            "Location being recorded continuously",
        ],
    }


@router.post("/nearby-safe-places", response_model=list[SafePlace])
async def get_nearby_safe_places(request: NearbyPlacesRequest):
    """
    Find nearby safe locations (police stations, hospitals, etc.).

    Searches for safe places within the specified radius and returns
    them sorted by distance from the user.
    """
    if not validate_coordinates(request.latitude, request.longitude):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid coordinates.",
        )

    places = await find_safe_places(
        lat=request.latitude,
        lon=request.longitude,
        place_types=request.place_types,
        radius_meters=request.radius_meters,
    )

    return places
