"""
SafeSpace AI — User Data Models
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, EmailStr


class EmergencyContact(BaseModel):
    """A trusted emergency contact."""
    name: str = Field(..., min_length=1, max_length=100)
    phone: str = Field(..., min_length=7, max_length=20)
    email: Optional[str] = None
    relationship: Optional[str] = None


class UserRegisterRequest(BaseModel):
    """Request body for user registration."""
    name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., min_length=5, max_length=100)
    phone: str = Field(..., min_length=7, max_length=20)
    password: str = Field(..., min_length=6, max_length=128)
    emergency_contacts: list[EmergencyContact] = Field(default_factory=list)


class UserLoginRequest(BaseModel):
    """Request body for user login."""
    email: str
    password: str


class UserUpdateContactsRequest(BaseModel):
    """Request body for updating emergency contacts."""
    emergency_contacts: list[EmergencyContact]


class UserProfile(BaseModel):
    """Full user profile response."""
    id: str
    name: str
    email: str
    phone: str
    emergency_contacts: list[EmergencyContact] = Field(default_factory=list)
    created_at: str
    last_active: Optional[str] = None


class UserLocationUpdate(BaseModel):
    """Location update from the mobile app."""
    user_id: str
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    accuracy_meters: Optional[float] = None
    speed_ms: Optional[float] = None
    bearing: Optional[float] = None
    timestamp: Optional[str] = None

    # Sensor data
    accelerometer_magnitude: Optional[float] = None
    ambient_light_lux: Optional[float] = None
    noise_level_db: Optional[float] = None
