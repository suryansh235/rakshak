"""
SafeSpace AI — Main Application Entry Point
Context-Aware Proactive Safety Assistant

FastAPI backend that integrates:
- AI-based risk prediction engine
- Safe routing with Google Maps
- Proactive alert system
- Emergency SOS features
- Real-time location tracking
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings

# ── Configure Logging ────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG if settings.app_debug else logging.INFO,
    format="%(asctime)s │ %(levelname)-8s │ %(name)-30s │ %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("safespace")


# ── Lifespan (Startup / Shutdown) ────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    logger.info("=" * 60)
    logger.info("🛡️  SafeSpace AI — Starting up...")
    logger.info("=" * 60)

    # Check API integrations
    if settings.has_google_maps:
        logger.info("✅ Google Maps API key configured")
    else:
        logger.warning("⚠️  Google Maps API key NOT set — using mock data")

    if settings.has_openweather:
        logger.info("✅ OpenWeatherMap API key configured")
    else:
        logger.warning("⚠️  OpenWeatherMap API key NOT set — using defaults")

    if settings.has_firebase:
        logger.info("✅ Firebase configured")
    else:
        logger.warning("⚠️  Firebase NOT configured — using in-memory store")

    # Load AI model
    from app.ai.predictor import load_model
    if load_model():
        logger.info("✅ AI risk prediction model loaded")
    else:
        logger.warning("⚠️  AI model not found — using rule-based fallback")
        logger.info("   Run: python -m app.ai.train_model")

    # Pre-load crime dataset
    from app.services.risk_service import _load_crime_data
    df = _load_crime_data()
    if not df.empty:
        logger.info(f"✅ Crime dataset loaded ({len(df)} records)")
    else:
        logger.warning("⚠️  Crime dataset not found — generate with: python -m app.ai.train_model")

    logger.info("=" * 60)
    logger.info(f"🚀 SafeSpace AI is ready at http://{settings.app_host}:{settings.app_port}")
    logger.info(f"📖 API Docs: http://localhost:{settings.app_port}/docs")
    logger.info("=" * 60)

    yield  # ← Application runs here

    logger.info("🛑 SafeSpace AI — Shutting down...")


# ── Create FastAPI App ───────────────────────────────
app = FastAPI(
    title="SafeSpace AI",
    description=(
        "Context-Aware Proactive Safety Assistant — "
        "AI-powered risk prediction, safe routing, and automatic emergency response."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS Middleware ──────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Register Routers ────────────────────────────────
from app.routes.user_routes import router as user_router
from app.routes.safety_routes import router as safety_router
from app.routes.route_routes import router as route_router
from app.routes.alert_routes import router as alert_router
from app.routes.emergency_routes import router as emergency_router

app.include_router(user_router)
app.include_router(safety_router)
app.include_router(route_router)
app.include_router(alert_router)
app.include_router(emergency_router)


# ── Global Exception Handler ────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An internal server error occurred.",
            "error": str(exc) if settings.app_debug else "Internal Server Error",
        },
    )


# ── Root Endpoint ────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    """Health check and API information."""
    return {
        "app": "SafeSpace AI",
        "version": "1.0.0",
        "description": "Context-Aware Proactive Safety Assistant",
        "status": "running",
        "docs": "/docs",
        "integrations": {
            "google_maps": settings.has_google_maps,
            "openweather": settings.has_openweather,
            "firebase": settings.has_firebase,
        },
        "endpoints": {
            "users": "/api/users",
            "safety": "/api/safety",
            "routes": "/api/routes",
            "alerts": "/api/alerts",
            "emergency": "/api/emergency",
        },
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check."""
    from app.ai.predictor import _model_loaded

    return {
        "status": "healthy",
        "services": {
            "api": True,
            "ai_model": _model_loaded,
            "google_maps": settings.has_google_maps,
            "openweather": settings.has_openweather,
            "firebase": settings.has_firebase,
        },
    }


# ── Run with Uvicorn (if executed directly) ──────────
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_debug,
        log_level="debug" if settings.app_debug else "info",
    )
