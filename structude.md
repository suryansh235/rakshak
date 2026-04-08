Backend Architecture Overview
Mobile App
    │
    ▼
FastAPI Backend
    │
    ├── Risk Engine
    ├── Routing Engine
    ├── Alert System
    ├── User Service
    ├── Location Service
    ├── AI Model
    ├── API Integrations
    │
    ▼
Database (Firebase / MongoDB)

Folder Structure
SafeSpace-AI/
│
├── app/
│   ├── main.py
│   ├── config.py
│   │
│   ├── routes/
│   │   ├── user_routes.py
│   │   ├── safety_routes.py
│   │   ├── route_routes.py
│   │   ├── alert_routes.py
│   │   └── emergency_routes.py
│   │
│   ├── services/
│   │   ├── risk_service.py
│   │   ├── routing_service.py
│   │   ├── alert_service.py
│   │   ├── location_service.py
│   │   ├── weather_service.py
│   │   └── places_service.py
│   │
│   ├── models/
│   │   ├── risk_model.py
│   │   ├── user_model.py
│   │   └── location_model.py
│   │
│   ├── utils/
│   │   ├── firebase.py
│   │   ├── helpers.py
│   │   └── constants.py
│   │
│   └── ai/
│       ├── train_model.py
│       └── predictor.py
│
├── data/
│   └── crime_dataset.csv
│
├── requirements.txt
└── README.md

Backend Flow
Mobile App sends location
        │
        ▼
Location Service
        │
        ▼
Weather API
Crime Dataset
Sensor Data
        │
        ▼
Risk Engine
        │
        ▼
AI Model
        │
        ▼
Risk Score Generated
        │
        ▼
Routing Engine
        │
        ▼
Safest Route Returned

Backend Responsibilities
Module	Responsibility
Risk Service	calculate risk
Routing Service	safe route
AI Model	predict risk
Alert Service	proactive alerts
Emergency Service	SOS
Places Service	safe locations
Weather Service	weather risk