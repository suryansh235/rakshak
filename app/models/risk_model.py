"""
SafeSpace AI — Risk Data Models
"""

from typing import Optional
from pydantic import BaseModel, Field


class RiskInput(BaseModel):
    """Input data for risk score calculation."""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)

    # Optional contextual signals — the service fills defaults if omitted
    hour: Optional[int] = Field(None, ge=0, le=23)
    crowd_density: Optional[str] = None      # empty | low | medium | high
    lighting: Optional[str] = None           # dark | dim | well_lit | bright
    weather_condition: Optional[str] = None  # clear, rain, fog, etc.
    visibility_km: Optional[float] = None

    # Sensor-derived
    accelerometer_magnitude: Optional[float] = None
    noise_level_db: Optional[float] = None
    ambient_light_lux: Optional[float] = None


class RiskFactor(BaseModel):
    """Individual risk factor breakdown."""
    name: str
    value: float = Field(..., ge=0.0, le=1.0)
    weight: float
    description: str


class RiskScore(BaseModel):
    """Computed risk score response."""
    score: float = Field(..., ge=0, le=100)
    level: str          # low | medium | high | critical
    factors: list[RiskFactor] = Field(default_factory=list)
    recommendation: str
    latitude: float
    longitude: float
    timestamp: str


class RiskZone(BaseModel):
    """A geographic zone with its risk assessment."""
    center_lat: float
    center_lon: float
    radius_meters: float
    risk_score: float
    risk_level: str
    crime_count: int = 0
    top_crime_types: list[str] = Field(default_factory=list)


class RiskHeatmapPoint(BaseModel):
    """Single point in the risk heatmap."""
    latitude: float
    longitude: float
    intensity: float = Field(..., ge=0.0, le=1.0)


class HeatmapRequest(BaseModel):
    """Request for risk heatmap data."""
    center_lat: float = Field(..., ge=-90, le=90)
    center_lon: float = Field(..., ge=-180, le=180)
    radius_km: float = Field(default=2.0, ge=0.1, le=50.0)
    grid_size: int = Field(default=10, ge=3, le=50)


class ZoneCheckRequest(BaseModel):
    """Request to check if a zone is safe."""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    radius_meters: float = Field(default=500, ge=100, le=5000)
