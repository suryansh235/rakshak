"""
SafeSpace AI — Synthetic Crime Dataset Generator & Model Trainer
Trains a RandomForestClassifier to predict risk level from contextual features.
"""

import os
import random
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report
import joblib

logger = logging.getLogger(__name__)

# ── Paths ────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
MODEL_DIR = Path(__file__).resolve().parent
DATASET_PATH = DATA_DIR / "crime_dataset.csv"
MODEL_PATH = MODEL_DIR / "trained_model.joblib"
LABEL_ENCODER_PATH = MODEL_DIR / "label_encoder.joblib"


def generate_synthetic_dataset(n_samples: int = 5000) -> pd.DataFrame:
    """
    Generate a synthetic crime / safety dataset.
    Features: latitude, longitude, hour, day_of_week, is_weekend, month,
              crowd_density, lighting, weather_code, crime_type, severity
    Target: risk_level (low, medium, high, critical)
    """
    random.seed(42)
    np.random.seed(42)

    crime_types = [
        "theft", "robbery", "assault", "burglary", "vandalism",
        "harassment", "fraud", "drug_offense", "vehicle_theft", "homicide",
    ]
    severity_map = {
        "theft": 3, "robbery": 7, "assault": 8, "burglary": 4,
        "vandalism": 2, "harassment": 5, "fraud": 1, "drug_offense": 4,
        "vehicle_theft": 3, "homicide": 10,
    }
    lighting_options = ["dark", "dim", "well_lit", "bright"]
    weather_codes = [0, 1, 2, 3, 4, 5]  # 0=clear, 5=severe storm
    crowd_options = [0, 1, 2, 3]  # 0=empty, 3=high

    records = []
    for _ in range(n_samples):
        # Random location (centred around a typical city)
        lat = round(random.uniform(12.85, 13.15), 6)
        lon = round(random.uniform(77.45, 77.75), 6)

        hour = random.randint(0, 23)
        day_of_week = random.randint(0, 6)
        is_weekend = 1 if day_of_week >= 5 else 0
        month = random.randint(1, 12)

        # Encode contextual features
        crowd = random.choices(crowd_options, weights=[20, 30, 30, 20])[0]
        lighting = random.choices(
            [0, 1, 2, 3],
            weights=[25, 25, 30, 20] if hour >= 18 or hour < 6 else [5, 15, 40, 40],
        )[0]
        weather = random.choices(weather_codes, weights=[40, 20, 15, 10, 10, 5])[0]

        crime_type = random.choice(crime_types)
        severity = severity_map[crime_type]

        # ── Compute risk level based on rules ──
        risk_score = 0.0
        # Time factor
        if hour >= 22 or hour < 5:
            risk_score += 25
        elif hour >= 18 or hour < 7:
            risk_score += 12

        # Crowd factor (less crowd = more risk)
        risk_score += (3 - crowd) * 8

        # Lighting factor (darker = more risk)
        risk_score += (3 - lighting) * 7

        # Weather factor
        risk_score += weather * 5

        # Crime severity
        risk_score += severity * 2.5

        # Weekend slight increase
        risk_score += is_weekend * 3

        # Add noise
        risk_score += random.gauss(0, 5)
        risk_score = max(0, min(100, risk_score))

        if risk_score < 25:
            risk_level = "low"
        elif risk_score < 50:
            risk_level = "medium"
        elif risk_score < 75:
            risk_level = "high"
        else:
            risk_level = "critical"

        records.append({
            "latitude": lat,
            "longitude": lon,
            "hour": hour,
            "day_of_week": day_of_week,
            "is_weekend": is_weekend,
            "month": month,
            "crowd_density": crowd,
            "lighting": lighting,
            "weather_code": weather,
            "crime_type": crime_type,
            "severity": severity,
            "risk_score": round(risk_score, 2),
            "risk_level": risk_level,
        })

    df = pd.DataFrame(records)
    return df


def train_model():
    """
    Train a RandomForestClassifier on the crime dataset.
    Saves the model and label encoder to disk.
    """
    # Generate dataset if it doesn't exist
    if not DATASET_PATH.exists():
        logger.info("Generating synthetic crime dataset...")
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        df = generate_synthetic_dataset()
        df.to_csv(DATASET_PATH, index=False)
        logger.info(f"Dataset saved to {DATASET_PATH} ({len(df)} records)")
    else:
        logger.info(f"Loading existing dataset from {DATASET_PATH}")
        df = pd.read_csv(DATASET_PATH)

    # ── Features & Target ──
    feature_cols = [
        "hour", "day_of_week", "is_weekend", "month",
        "crowd_density", "lighting", "weather_code", "severity",
    ]
    X = df[feature_cols].values
    y = df["risk_level"].values

    # Encode target
    le = LabelEncoder()
    y_encoded = le.fit_transform(y)

    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )

    # Train RandomForest
    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=12,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    # Evaluate
    y_pred = model.predict(X_test)
    report = classification_report(y_test, y_pred, target_names=le.classes_)
    logger.info(f"Model Classification Report:\n{report}")
    print(f"\n{'='*60}")
    print("SafeSpace AI — Risk Prediction Model Training Complete")
    print(f"{'='*60}")
    print(report)

    accuracy = model.score(X_test, y_test)
    print(f"Accuracy: {accuracy:.4f}")

    # Save model and encoder
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    joblib.dump(le, LABEL_ENCODER_PATH)
    logger.info(f"Model saved to {MODEL_PATH}")
    print(f"Model saved to {MODEL_PATH}")
    print(f"Label encoder saved to {LABEL_ENCODER_PATH}")

    return model, le


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    train_model()
