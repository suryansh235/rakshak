"""
SafeSpace AI — Alert Service
Manages proactive alerts, zone entry warnings, and emergency notifications.
"""

import logging
from datetime import datetime
from typing import Optional

from app.utils.firebase import create_document, query_documents, get_all_documents
from app.utils.helpers import generate_unique_id, haversine_distance
from app.utils.constants import (
    ALERT_TYPE_ZONE_ENTRY,
    ALERT_TYPE_HIGH_RISK,
    ALERT_TYPE_ROUTE_DEVIATION,
    ALERT_TYPE_WEATHER,
    ALERT_TYPE_EMERGENCY,
    ALERT_TYPE_SILENT,
    ALERT_SEVERITY_INFO,
    ALERT_SEVERITY_WARNING,
    ALERT_SEVERITY_CRITICAL,
    RISK_THRESHOLD_MEDIUM,
    RISK_THRESHOLD_HIGH,
)
from app.services.risk_service import calculate_risk_score

logger = logging.getLogger(__name__)


async def create_proactive_alert(
    user_id: str,
    lat: float,
    lon: float,
    alert_type: str = ALERT_TYPE_HIGH_RISK,
    custom_message: Optional[str] = None,
) -> dict:
    """
    Create a proactive safety alert based on current risk assessment.
    """
    risk = await calculate_risk_score(lat, lon)

    # Determine severity from risk score
    if risk.score >= RISK_THRESHOLD_HIGH:
        severity = ALERT_SEVERITY_CRITICAL
    elif risk.score >= RISK_THRESHOLD_MEDIUM:
        severity = ALERT_SEVERITY_WARNING
    else:
        severity = ALERT_SEVERITY_INFO

    message = custom_message or _generate_alert_message(alert_type, risk.score, risk.level)

    alert = {
        "alert_id": generate_unique_id(),
        "user_id": user_id,
        "type": alert_type,
        "severity": severity,
        "message": message,
        "risk_score": risk.score,
        "risk_level": risk.level,
        "latitude": lat,
        "longitude": lon,
        "recommendation": risk.recommendation,
        "created_at": datetime.now().isoformat(),
        "acknowledged": False,
        "active": True,
    }

    await create_document("alerts", alert["alert_id"], alert)
    logger.info(f"Alert created: {alert['alert_id']} — {severity} — {alert_type}")

    return alert


async def send_zone_alert(
    user_id: str,
    lat: float,
    lon: float,
) -> dict:
    """
    Check if user is entering an unsafe zone and send an alert.
    """
    risk = await calculate_risk_score(lat, lon)

    if risk.score < RISK_THRESHOLD_MEDIUM:
        return {
            "alert_triggered": False,
            "risk_score": risk.score,
            "message": "Area is within safe thresholds.",
        }

    alert = await create_proactive_alert(
        user_id=user_id,
        lat=lat,
        lon=lon,
        alert_type=ALERT_TYPE_ZONE_ENTRY,
        custom_message=f"⚠️ You are entering a {risk.level}-risk area (score: {risk.score:.0f}/100). {risk.recommendation}",
    )

    return {
        "alert_triggered": True,
        "alert": alert,
    }


async def evaluate_alert_need(
    user_id: str,
    lat: float,
    lon: float,
    previous_risk_score: Optional[float] = None,
) -> dict:
    """
    Continuous risk evaluation — determines if a new alert should be sent.
    Compares current risk to previous risk to avoid alert fatigue.
    """
    risk = await calculate_risk_score(lat, lon)

    should_alert = False
    alert_type = ALERT_TYPE_HIGH_RISK
    reason = ""

    if risk.score >= RISK_THRESHOLD_HIGH:
        should_alert = True
        reason = "Current location has high risk score."
        alert_type = ALERT_TYPE_HIGH_RISK

    elif previous_risk_score is not None:
        risk_increase = risk.score - previous_risk_score
        if risk_increase > 20:
            should_alert = True
            reason = f"Risk increased significantly (+{risk_increase:.0f} points)."
            alert_type = ALERT_TYPE_HIGH_RISK

    result = {
        "current_risk_score": risk.score,
        "current_risk_level": risk.level,
        "previous_risk_score": previous_risk_score,
        "should_alert": should_alert,
        "reason": reason,
    }

    if should_alert:
        alert = await create_proactive_alert(
            user_id=user_id,
            lat=lat,
            lon=lon,
            alert_type=alert_type,
        )
        result["alert"] = alert

    return result


async def get_user_alerts(user_id: str, active_only: bool = True) -> list[dict]:
    """Retrieve alerts for a user."""
    alerts = await query_documents("alerts", "user_id", "==", user_id, limit=50)

    if active_only:
        alerts = [a for a in alerts if a.get("active", True)]

    # Sort by created_at descending
    alerts.sort(key=lambda a: a.get("created_at", ""), reverse=True)
    return alerts


async def create_emergency_alert(
    user_id: str,
    lat: float,
    lon: float,
    silent: bool = False,
) -> dict:
    """
    Create an emergency alert (SOS or silent).
    """
    alert_type = ALERT_TYPE_SILENT if silent else ALERT_TYPE_EMERGENCY

    alert = {
        "alert_id": generate_unique_id(),
        "user_id": user_id,
        "type": alert_type,
        "severity": ALERT_SEVERITY_CRITICAL,
        "message": "🚨 EMERGENCY ALERT — User has triggered SOS." if not silent else "🔇 Silent emergency triggered.",
        "latitude": lat,
        "longitude": lon,
        "created_at": datetime.now().isoformat(),
        "acknowledged": False,
        "active": True,
        "emergency": True,
        "silent": silent,
    }

    await create_document("alerts", alert["alert_id"], alert)
    logger.critical(f"EMERGENCY ALERT: {alert['alert_id']} for user {user_id} at ({lat}, {lon})")

    return alert


def _generate_alert_message(alert_type: str, score: float, level: str) -> str:
    """Generate contextual alert message."""
    messages = {
        ALERT_TYPE_ZONE_ENTRY: f"⚠️ Entering {level}-risk zone (risk score: {score:.0f}/100).",
        ALERT_TYPE_HIGH_RISK: f"🔴 High risk detected in your area (score: {score:.0f}/100). Stay alert.",
        ALERT_TYPE_ROUTE_DEVIATION: "📍 You have deviated from your planned safe route.",
        ALERT_TYPE_WEATHER: f"🌧️ Weather conditions are increasing risk (score: {score:.0f}/100).",
        ALERT_TYPE_EMERGENCY: "🚨 Emergency mode activated — contacts are being notified.",
        ALERT_TYPE_SILENT: "🔇 Silent emergency — your location is being shared discreetly.",
    }
    return messages.get(alert_type, f"Safety alert: risk level is {level}.")
