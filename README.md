# 🛡️ SafeSpace AI

**Context-Aware Proactive Safety Assistant**

> *"SafeSpace AI predicts risk and guides users safely using context-aware intelligence."*

---

## Overview

SafeSpace AI is an intelligent safety backend that **proactively prevents unsafe situations** using AI-based risk prediction, safe routing, and automatic alerts. Unlike traditional safety apps that react *after* emergencies, SafeSpace AI continuously monitors contextual signals to **predict risks before they happen**.

## 🏗️ Architecture

```
Mobile App
    │
    ▼
FastAPI Backend
    │
    ├── Risk Engine ──────── AI-powered risk scoring (0–100)
    ├── Routing Engine ───── Safe route calculation via Google Maps
    ├── Alert System ─────── Proactive & emergency alerts
    ├── User Service ─────── Registration, auth, contacts
    ├── Location Service ─── Real-time tracking & anomaly detection
    ├── AI Model ─────────── RandomForest risk classifier
    └── API Integrations ─── Google Maps, OpenWeatherMap, Firebase
         │
         ▼
    Database (Firebase / In-Memory)
```

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🧠 **AI Risk Prediction** | ML model trained on crime data predicts risk levels |
| 📊 **Dynamic Risk Score** | 0–100 score from time, weather, crime, crowd, lighting |
| 🗺️ **Safe Routing** | Google Maps integration with risk-scored route segments |
| 🔴 **Risk Heatmap** | Geographic risk visualization grid |
| ⚠️ **Proactive Alerts** | Warnings before entering unsafe zones |
| 🚨 **SOS Emergency** | One-tap emergency with contact notification |
| 🔇 **Silent Alert** | Discreet emergency for dangerous situations |
| 📍 **Live Location Sharing** | Share tracking link with emergency contacts |
| 🏥 **Safe Places** | Nearby police, hospitals, fire stations |
| 📱 **Anomaly Detection** | Detects running, sudden stops, device shaking |
| 📐 **Route Deviation** | Alerts when user leaves planned safe path |

## 📁 Project Structure

```
SafeSpace-AI/
├── app/
│   ├── main.py              # FastAPI entry point
│   ├── config.py             # Environment settings
│   ├── routes/
│   │   ├── user_routes.py    # User registration & auth
│   │   ├── safety_routes.py  # Risk scoring & heatmaps
│   │   ├── route_routes.py   # Safe routing
│   │   ├── alert_routes.py   # Proactive alerts
│   │   └── emergency_routes.py  # SOS & emergency
│   ├── services/
│   │   ├── risk_service.py   # Core risk engine
│   │   ├── routing_service.py # Route calculation
│   │   ├── alert_service.py  # Alert management
│   │   ├── location_service.py # Location tracking
│   │   ├── weather_service.py # Weather API
│   │   └── places_service.py  # Safe places
│   ├── models/
│   │   ├── user_model.py     # User data models
│   │   ├── risk_model.py     # Risk data models
│   │   └── location_model.py # Location data models
│   ├── utils/
│   │   ├── firebase.py       # Firebase / in-memory DB
│   │   ├── helpers.py        # Utility functions
│   │   └── constants.py      # Configuration constants
│   └── ai/
│       ├── train_model.py    # ML model training
│       └── predictor.py      # Risk prediction
├── data/
│   └── crime_dataset.csv     # Training dataset
├── requirements.txt
├── .env.example
└── README.md
```

## 🚀 Quick Start

### 1. Clone & Install

```bash
# Install Python dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your API keys (optional — app works without them)
```

### 3. Train AI Model

```bash
python -m app.ai.train_model
```

This generates the synthetic crime dataset and trains the RandomForest risk classifier.

### 4. Run the Server

```bash
python -m app.main
# or
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Open API Docs

→ **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
→ **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

## 🔑 API Keys (Optional)

The app works without API keys using mock/fallback data. For full functionality:

| API | Purpose | Get Key |
|-----|---------|---------|
| Google Maps | Routing, places, geocoding | [console.cloud.google.com](https://console.cloud.google.com) |
| OpenWeatherMap | Weather-based risk | [openweathermap.org/api](https://openweathermap.org/api) |
| Firebase | Cloud database | [firebase.google.com](https://firebase.google.com) |

## 📡 API Endpoints

### Users
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/users/register` | Register new user |
| POST | `/api/users/login` | Authenticate user |
| GET | `/api/users/{id}` | Get user profile |
| PUT | `/api/users/{id}/contacts` | Update emergency contacts |
| POST | `/api/users/location` | Send location update |

### Safety & Risk
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/safety/risk-score` | Calculate risk score for location |
| POST | `/api/safety/heatmap` | Get risk heatmap data |
| POST | `/api/safety/check-zone` | Check zone safety |

### Safe Routing
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/routes/safe-route` | Get safest route |
| POST | `/api/routes/compare` | Compare route alternatives |
| POST | `/api/routes/deviation-check` | Check route deviation |

### Alerts
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/alerts/create` | Create proactive alert |
| GET | `/api/alerts/{user_id}` | Get user alerts |
| POST | `/api/alerts/zone-entry` | Zone entry alert |
| POST | `/api/alerts/evaluate` | Continuous risk evaluation |

### Emergency
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/emergency/sos` | Trigger SOS |
| POST | `/api/emergency/share-location` | Share live location |
| POST | `/api/emergency/silent-alert` | Silent emergency |
| POST | `/api/emergency/nearby-safe-places` | Find safe places |

## 🧠 Risk Score Components

The risk score (0–100) is calculated from six weighted factors:

| Factor | Weight | Source |
|--------|--------|--------|
| Crime History | 30% | Crime dataset analysis |
| Time of Day | 15% | System clock |
| Crowd Density | 15% | Google Places / heuristic |
| Lighting | 15% | Time-based / sensor data |
| AI Prediction | 15% | RandomForest ML model |
| Weather | 10% | OpenWeatherMap API |

## 🔮 Future Improvements

- Voice assistant integration
- Smart wearable support
- Real-time CCTV analysis
- Crowd density ML model
- WebSocket real-time updates
- Push notification service

## 👥 Contributors

SafeSpace AI Team

---

*Built with FastAPI, Scikit-learn, Google Maps API, and OpenWeatherMap*
