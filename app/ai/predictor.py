"""
SafeSpace AI — AI Risk Predictor
Loads the trained model and provides risk prediction from contextual features.
"""

import logging
from pathlib import Path
from typing import Optional

import numpy as np
import joblib

logger = logging.getLogger(__name__)

# ── Model Paths ──────────────────────────────────────
MODEL_DIR = Path(__file__).resolve().parent
MODEL_PATH = MODEL_DIR / "trained_model.joblib"
LABEL_ENCODER_PATH = MODEL_DIR / "label_encoder.joblib"

# ── Global Model Cache ──────────────────────────────
_model = None
_label_encoder = None
_model_loaded = False


def load_model():
    """Load the trained model and label encoder from disk."""
    global _model, _label_encoder, _model_loaded

    if _model_loaded:
        return True

    if not MODEL_PATH.exists() or not LABEL_ENCODER_PATH.exists():
        logger.warning(
            "Trained model not found. Run 'python -m app.ai.train_model' to train. "
            "Using rule-based fallback."
        )
        _model_loaded = False
        return False

    try:
        _model = joblib.load(MODEL_PATH)
        _label_encoder = joblib.load(LABEL_ENCODER_PATH)
        _model_loaded = True
        logger.info("AI risk prediction model loaded successfully.")
        return True
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        _model_loaded = False
        return False


def predict_risk(
    hour: int,
    day_of_week: int,
    is_weekend: int,
    month: int,
    crowd_density: int,
    lighting: int,
    weather_code: int,
    severity: int,
) -> dict:
    """
    Predict risk level using the trained ML model.

    Args:
        hour:           0–23
        day_of_week:    0–6 (Mon–Sun)
        is_weekend:     0 or 1
        month:          1–12
        crowd_density:  0 (empty) – 3 (high)
        lighting:       0 (dark) – 3 (bright)
        weather_code:   0 (clear) – 5 (severe)
        severity:       1–10 (area crime severity)

    Returns:
        dict with 'risk_level', 'confidence', and 'probabilities'
    """
    features = np.array([[
        hour, day_of_week, is_weekend, month,
        crowd_density, lighting, weather_code, severity,
    ]])

    # Use ML model if loaded
    if _model_loaded and _model is not None and _label_encoder is not None:
        prediction = _model.predict(features)[0]
        probabilities = _model.predict_proba(features)[0]
        risk_level = _label_encoder.inverse_transform([prediction])[0]
        confidence = float(max(probabilities))

        prob_dict = {}
        for i, cls in enumerate(_label_encoder.classes_):
            prob_dict[cls] = round(float(probabilities[i]), 4)

        return {
            "risk_level": risk_level,
            "confidence": round(confidence, 4),
            "probabilities": prob_dict,
            "model": "random_forest",
        }

    # ── Rule-based fallback ──────────────────────────
    return _fallback_predict(
        hour, day_of_week, is_weekend, month,
        crowd_density, lighting, weather_code, severity
    )


def _fallback_predict(
    hour: int,
    day_of_week: int,
    is_weekend: int,
    month: int,
    crowd_density: int,
    lighting: int,
    weather_code: int,
    severity: int,
) -> dict:
    """Rule-based risk prediction when ML model is unavailable."""
    score = 0.0

    # Time factor
    if hour >= 22 or hour < 5:
        score += 25
    elif hour >= 18 or hour < 7:
        score += 12

    # Crowd (less = riskier)
    score += (3 - crowd_density) * 8

    # Lighting (darker = riskier)
    score += (3 - lighting) * 7

    # Weather
    score += weather_code * 5

    # Crime severity in area
    score += severity * 2.5

    # Weekend
    score += is_weekend * 3

    score = max(0, min(100, score))

    if score < 25:
        level = "low"
    elif score < 50:
        level = "medium"
    elif score < 75:
        level = "high"
    else:
        level = "critical"

    return {
        "risk_level": level,
        "confidence": 0.75,  # fixed confidence for rule-based
        "probabilities": {level: 0.75},
        "model": "rule_based_fallback",
    }


def get_ai_risk_factor(
    hour: int = 12,
    crowd_density: int = 2,
    lighting: int = 2,
    weather_code: int = 0,
    severity: int = 3,
) -> float:
    """
    Convenience function that returns the AI risk as a 0.0–1.0 factor
    for integration with the composite risk scoring system.
    """
    result = predict_risk(
        hour=hour,
        day_of_week=0,
        is_weekend=0,
        month=1,
        crowd_density=crowd_density,
        lighting=lighting,
        weather_code=weather_code,
        severity=severity,
    )

    level_map = {"low": 0.15, "medium": 0.45, "high": 0.75, "critical": 0.95}
    return level_map.get(result["risk_level"], 0.5)


# Attempt to load model on import
load_model()
