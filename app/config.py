"""
SafeSpace AI — Application Configuration
Loads settings from environment variables / .env file.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # ── App ──────────────────────────────────────────
    app_env: str = Field(default="development", alias="APP_ENV")
    app_debug: bool = Field(default=True, alias="APP_DEBUG")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")

    # ── Google Maps ──────────────────────────────────
    google_maps_api_key: str = Field(default="", alias="GOOGLE_MAPS_API_KEY")

    # ── OpenWeatherMap ───────────────────────────────
    openweather_api_key: str = Field(default="", alias="OPENWEATHER_API_KEY")

    # ── Firebase ─────────────────────────────────────
    firebase_credentials_path: str = Field(
        default="firebase_credentials.json",
        alias="FIREBASE_CREDENTIALS_PATH",
    )
    firebase_project_id: str = Field(default="", alias="FIREBASE_PROJECT_ID")

    # ── Risk Thresholds ──────────────────────────────
    risk_high_threshold: int = Field(default=70, alias="RISK_HIGH_THRESHOLD")
    risk_medium_threshold: int = Field(default=40, alias="RISK_MEDIUM_THRESHOLD")

    # ── AI Model ─────────────────────────────────────
    ai_model_path: str = Field(
        default="app/ai/trained_model.joblib",
        alias="AI_MODEL_PATH",
    )

    # ── Helpers ──────────────────────────────────────
    @property
    def has_google_maps(self) -> bool:
        return bool(self.google_maps_api_key) and self.google_maps_api_key != "your_google_maps_api_key_here"

    @property
    def has_openweather(self) -> bool:
        return bool(self.openweather_api_key) and self.openweather_api_key != "your_openweather_api_key_here"

    @property
    def has_firebase(self) -> bool:
        return bool(self.firebase_project_id) and self.firebase_project_id != "your_firebase_project_id"

    model_config = {
        "env_file": str(BASE_DIR / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


# Singleton settings instance
settings = Settings()
