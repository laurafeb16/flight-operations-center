```markdown
# Flight Operations Center — Predictive Simulation Platform

A predictive simulation platform for airline operations built on 2023 flight data. This repository implements a medallion-style ETL pipeline (bronze → silver → gold), data quality and quarantine, feature engineering, ML training for delay & cancellation prediction, and a FastAPI backend to serve analytics and model-powered endpoints. The repository also includes a frontend (React / Vite or React Create App) for dashboarding and interacting with the API.

This README explains how the pieces fit together and how to run the full stack locally (DB + backend + frontend).

---

Table of Contents
- Project Overview
- Repository Layout
- Frontend (new) — where it is & how to run
- Key Components
- Prerequisites
- Quick Start (local)
  - Clone & dependencies
  - Environment variables
  - PostgreSQL setup
  - Bronze → Silver → Gold pipeline
  - Train models
  - Run backend API
  - Run frontend
- Data expectations
- ML models & usage
- Troubleshooting & notes
- Contributing
- License & contact

---

Project Overview
- Purpose: Load, clean, transform, and enrich 2023 US flights + weather + airports data to produce ML-ready features and train prediction models (departure delay and cancellation risk). The system also includes simulation endpoints and a frontend dashboard.
- Architecture: Medallion design
  - Bronze: raw CSV ingestion into PostgreSQL
  - Silver: data quality checks, quarantine, standardized schema
  - Gold: feature engineering and aggregated, ML-ready tables
  - ML: model training and saved artifacts for inference
  - Frontend: dashboard (maps, KPIs, simulations) that consumes the FastAPI backend

Repository Layout (high level)
- pipeline/
  - bronze_ingestion.py — loads CSVs into bronze tables
  - silver_transformation.py — QA, quarantine, transforms bronze → silver
  - gold_agreggate.py — gold-layer feature SQL / aggregation (engineered features)
- backend/
  - main.py — FastAPI application (API endpoints)
  - db/connection.py — shared DB engine wrapper (used by API)
  - ml/
    - delay_predictor.py — DelayPredictor and CancellationPredictor classes
    - saved/ — trained model artifacts (.pkl, training_report.json)
  - train_models.py — script to train models and persist artifacts
  - debug_train.py — lightweight script to debug training pipeline
  - config.py — central settings (DATABASE_URL, server, CORS)
- frontend/
  - (React / Vite or Create React App app) — dashboard UI (JS/TS)
  - README or package.json inside frontend/ describes scripts and dependencies
- data/bronze/ (expected)
  - airports_geolocation.csv
  - weather_meteo_by_airport.csv
  - us_flights_2023_01.csv ... us_flights_2023_12.csv
  - us_cancelled_div_2023_01.csv ... us_cancelled_div_2023_12.csv
- docs/ — development notes and logs (DEVELOPMENT_LOG.md)
- requirements.txt

---

Frontend (where it lives & how to run)
The frontend application is located in the `frontend/` directory. It is a JavaScript/TypeScript React app (the repo language composition shows JavaScript) used to display KPIs, maps, network visualizations and run scenario simulations against the API.

Common tasks:
- Install dependencies
  - If the app uses npm/yarn/pnpm: `cd frontend && npm install` (or `yarn`)
- Run in development
  - Typical commands:
    - `npm run dev` (Vite) or
    - `npm start` (Create React App)
  - The dev server usually runs on:
    - Vite default: http://localhost:5173
    - Create React App default: http://localhost:3000
- Environment variable to point to backend
  - The frontend will usually read an environment variable to locate the API backend. Common names:
    - Vite: `VITE_API_URL=http://localhost:8000/api/v1`
    - Create React App: `REACT_APP_API_URL=http://localhost:8000/api/v1`
  - Example (macOS/Linux):
    ```bash
    cd frontend
    VITE_API_URL="http://localhost:8000/api/v1" npm run dev
    ```
  - Example (Windows PowerShell):
    ```powershell
    cd frontend
    $env:VITE_API_URL="http://localhost:8000/api/v1"; npm run dev
    ```

Notes:
- The backend config (`backend/config.py`) allows CORS for:
  - http://localhost:3000 (React default)
  - http://localhost:5173 (Vite default)
  - `*` for development (restrict in production)
- If the frontend expects a particular env variable name you can open `frontend/package.json` or `frontend/README.md` to confirm. If not present, set both `VITE_API_URL` and `REACT_APP_API_URL` as needed.

Build for production:
- `cd frontend && npm run build` — generates a `dist/` or `build/` folder. Serve with static hosting or integrate into backend static files.

---

Key Components & Where to Start
- Ingestion (Bronze)
  - pipeline/bronze_ingestion.py creates bronze tables and loads CSVs.
- Transformation & QA (Silver)
  - pipeline/silver_transformation.py runs QA rules, quarantines bad rows, and writes clean rows to silver_us_flights.
- Gold / Feature Engineering
  - pipeline/gold_agreggate.py contains SQL/logic to create gold tables used for ML and analytics.
- ML Training & Models
  - backend/train_models.py trains models and saves artifacts to backend/ml/saved/.
- API
  - backend/main.py exposes endpoints for KPIs, network analytics, weather impact, and simulations.
- Frontend
  - frontend/ — interactive dashboard that consumes backend endpoints.

---

Prerequisites
- Python 3.9+ (3.10 recommended)
- PostgreSQL (local or remote)
- Node.js + npm/yarn (for frontend)
- pip

Install Python packages:
```bash
python -m venv .venv
source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

Install Node packages (frontend):
```bash
cd frontend
npm install
```

---

Quick Start (local)
1. Start PostgreSQL and create database `flights`, user, grant permissions.
2. Add CSV files to `data/bronze/` (airports, weather, flights, cancelled).
3. Set environment variables in `.env`:
```env
DATABASE_URL=postgresql+psycopg2://postgres:password@localhost:5432/flights
HOST=0.0.0.0
PORT=8000
```
4. Ingest bronze data:
```bash
python pipeline/bronze_ingestion.py
```
5. Transform to silver (QA):
```bash
python pipeline/silver_transformation.py
```
6. Build gold aggregates:
```bash
python pipeline/gold_agreggate.py
```
7. Train models:
```bash
python backend/train_models.py
```
8. Run backend API:
```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```
9. Run frontend:
```bash
cd frontend
# example for Vite
VITE_API_URL="http://localhost:8000/api/v1" npm run dev
# or for CRA:
REACT_APP_API_URL="http://localhost:8000/api/v1" npm start
```
10. Open the frontend in your browser (http://localhost:5173 or http://localhost:3000).

Full-stack development tip:
- Start the DB first, run the pipeline to populate gold tables, train models, then run the backend and frontend. The frontend expects the backend endpoints described in backend/main.py.

---

Data expectations & CSV schema notes
- Bronze ingestion scripts attempt to normalize common column name variants, but consistent CSV schemas are easier.
- Weather CSV: `time`, `airport_id`, `prcp`, `wspd`, `tavg`, etc.
- Flight CSVs: columns like `FlightDate`/`flightdate`, `Day_Of_Week`/`day_of_week`, `Airline`/`airline`, `Tail_Number`, `Dep_Airport`, `Arr_Airport`, `Dep_Delay`, `Arr_Delay`, `Dep_Delay_Tag`.
- If files differ, inspect `pipeline/bronze_ingestion.py` and `pipeline/silver_transformation.py` for mapping logic.

---

ML models & usage [IN DEVELOPMENT]
- Delay predictor: XGBoost model saved to `backend/ml/saved/delay_predictor.pkl`.
- Cancellation predictor: LightGBM model saved to `backend/ml/saved/cancellation_predictor.pkl`.
- Use the provided predictor classes in `backend/ml/delay_predictor.py` to load and call `predict()`; ensure feature table `gold_predictive_features` is created in the DB.

---

Troubleshooting
- DATABASE_URL mismatch across scripts — set `.env` and export DATABASE_URL before running any script.
- Frontend API URL env var must match backend host/port.
- For large datasets use a proper Postgres instance with sufficient resources — SQLite is insufficient for the full gold-layer workload.
- Filename note: the gold module is `pipeline/gold_agreggate.py` (typo in filename). Use that exact name.

---

Development notes & recommended next steps
- Add a `frontend/README.md` with exact run/build commands and the required env var name (VITE_API_URL / REACT_APP_API_URL).
- Add Docker Compose to orchestrate Postgres, backend, and frontend for easier local setup.
- Add small sample CSVs in `data/sample/` for CI tests so the pipeline and training can be validated quickly without the full dataset.


```