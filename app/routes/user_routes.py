"""
SafeSpace AI — User Routes
Handles user registration, authentication, and profile management.
"""

from datetime import datetime
from fastapi import APIRouter, HTTPException, status

from app.models.user_model import (
    UserRegisterRequest,
    UserLoginRequest,
    UserUpdateContactsRequest,
    UserProfile,
    UserLocationUpdate,
)
from app.utils.firebase import create_document, get_document, update_document
from app.utils.helpers import generate_unique_id
from app.services.location_service import track_user_location

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.post("/register", response_model=dict, status_code=status.HTTP_201_CREATED)
async def register_user(request: UserRegisterRequest):
    """
    Register a new user with their emergency contacts.
    """
    user_id = generate_unique_id()

    user_data = {
        "name": request.name,
        "email": request.email,
        "phone": request.phone,
        "password_hash": _hash_password(request.password),
        "emergency_contacts": [c.model_dump() for c in request.emergency_contacts],
        "created_at": datetime.now().isoformat(),
        "last_active": datetime.now().isoformat(),
        "is_active": True,
    }

    result = await create_document("users", user_id, user_data)

    return {
        "success": True,
        "message": "User registered successfully.",
        "user_id": user_id,
        "name": request.name,
        "email": request.email,
    }


@router.post("/login", response_model=dict)
async def login_user(request: UserLoginRequest):
    """
    Authenticate a user by email and password.
    Returns user profile on success.
    """
    from app.utils.firebase import query_documents

    users = await query_documents("users", "email", "==", request.email, limit=1)

    if not users:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    user = users[0]

    if user.get("password_hash") != _hash_password(request.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    # Update last active
    await update_document("users", user["id"], {
        "last_active": datetime.now().isoformat()
    })

    return {
        "success": True,
        "message": "Login successful.",
        "user_id": user["id"],
        "name": user.get("name"),
        "email": user.get("email"),
    }


@router.get("/{user_id}", response_model=dict)
async def get_user_profile(user_id: str):
    """
    Get a user's profile by ID.
    """
    user = await get_document("users", user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    # Don't return password hash
    user.pop("password_hash", None)
    return user


@router.put("/{user_id}/contacts", response_model=dict)
async def update_emergency_contacts(user_id: str, request: UserUpdateContactsRequest):
    """
    Update a user's emergency contacts.
    """
    user = await get_document("users", user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    contacts_data = [c.model_dump() for c in request.emergency_contacts]
    await update_document("users", user_id, {
        "emergency_contacts": contacts_data,
    })

    return {
        "success": True,
        "message": f"Emergency contacts updated ({len(contacts_data)} contacts).",
        "contacts": contacts_data,
    }


@router.post("/location", response_model=dict)
async def update_user_location(update: UserLocationUpdate):
    """
    Receive a location update from the mobile app.
    Tracks movement and analyzes patterns.
    """
    result = await track_user_location(update)
    return result


def _hash_password(password: str) -> str:
    """Simple hash for demo purposes. Use bcrypt in production."""
    import hashlib
    return hashlib.sha256(password.encode()).hexdigest()
