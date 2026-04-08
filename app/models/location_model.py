"""
SafeSpace AI — Location & Route Data Models
"""

from typing import Optional
from pydantic import BaseModel, Field


class Coordinate(BaseModel):
    """A single geographic coordinate."""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class SafeRouteRequest(BaseModel):
    """Request for the safest route between two points."""
    origin_lat: float = Field(..., ge=-90, le=90)
    origin_lon: float = Field(..., ge=-180, le=180)
    destination_lat: float = Field(..., ge=-90, le=90)
    destination_lon: float = Field(..., ge=-180, le=180)
    mode: str = Field(default="walking", pattern="^(walking|driving|bicycling|transit)$")
    avoid_high_risk: bool = True


class RouteStep(BaseModel):
    """A single step in a route."""
    instruction: str
    distance_meters: float
    duration_seconds: float
    start: Coordinate
    end: Coordinate
    risk_score: Optional[float] = None


class RouteResponse(BaseModel):
    """Full route response with safety scoring."""
    route_id: str
    origin: Coordinate
    destination: Coordinate
    total_distance_meters: float
    total_duration_seconds: float
    average_risk_score: float
    risk_level: str
    steps: list[RouteStep] = Field(default_factory=list)
    polyline: Optional[str] = None
    warnings: list[str] = Field(default_factory=list)


class RouteCompareRequest(BaseModel):
    """Request to compare safety of multiple routes."""
    origin_lat: float = Field(..., ge=-90, le=90)
    origin_lon: float = Field(..., ge=-180, le=180)
    destination_lat: float = Field(..., ge=-90, le=90)
    destination_lon: float = Field(..., ge=-180, le=180)
    mode: str = Field(default="walking")


class RouteDeviationRequest(BaseModel):
    """Check if user deviated from planned route."""
    user_id: str
    current_lat: float = Field(..., ge=-90, le=90)
    current_lon: float = Field(..., ge=-180, le=180)
    planned_route_id: Optional[str] = None
    # If no route_id, provide planned waypoints
    planned_waypoints: list[Coordinate] = Field(default_factory=list)


class RouteDeviationResponse(BaseModel):
    """Route deviation check result."""
    deviated: bool
    deviation_meters: float
    current_risk_score: float
    message: str
    suggested_action: Optional[str] = None


class SafePlace(BaseModel):
    """A nearby safe location."""
    name: str
    place_type: str
    latitude: float
    longitude: float
    distance_meters: float
    address: Optional[str] = None
    is_open: Optional[bool] = None
    rating: Optional[float] = None


class NearbyPlacesRequest(BaseModel):
    """Request for nearby safe places."""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    radius_meters: float = Field(default=1500, ge=100, le=10000)
    place_types: list[str] = Field(default_factory=lambda: ["police", "hospital"])
