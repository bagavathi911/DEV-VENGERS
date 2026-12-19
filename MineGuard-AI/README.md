# MineGuard AI

MineGuard AI is an educational open-pit mine rockfall-risk dashboard built with
synthetic monitoring data. It combines trained machine-learning models,
rule-based warnings, anomaly detection, historical records, and interactive
what-if simulations in a Flask and React application.

The project is intended to demonstrate how mine-monitoring data could be
presented and analyzed. It is **not** validated for real mine-safety decisions,
evacuation planning, or worker protection.

## What the project does

- Displays a summary of mine zones, latest risk classifications, anomalies,
  and active alerts.
- Shows synthetic zone locations on an interactive map.
- Charts rainfall, displacement, displacement rate, crack width, and crack
  change over time.
- Runs three classifiers - Random Forest, XGBoost, and Decision Tree - for
  Low, Medium, and High risk predictions.
- Uses Isolation Forest to flag readings that are statistically unusual
  compared with the training data.
- Adds illustrative rule-based warnings for high displacement, crack widening,
  rainfall, soil moisture, and weak rock.
- Supports manual risk predictions, what-if simulations, and scripted five-day
  scenarios.
- Stores monitoring records, predictions, alerts, and simulation history in
  SQLite.
- Accepts CSV uploads for validating and importing new monitoring records.

## Dashboard pages

The React dashboard includes:

- **Overview** - zone counts, latest risk totals, anomaly count, and recent alerts.
- **Risk Map** - synthetic zone locations colored by latest risk.
- **Analytics** - historical charts and latest displacement-rate comparisons.
- **AI Prediction** - enter readings and save a prediction to database history.
- **What-if** - modify readings and compare the result with the latest zone
  baseline; the scenario is stored in simulation history without creating a
  prediction or alert.
- **Anomalies** - rank zones by Isolation Forest score and inspect unusual
  features.
- **Alerts** - review active alerts and superseded alert history.
- **5-Day Simulation** - step through scripted stable, increasing-risk, and
  anomalous scenarios.
- **Model Comparison** - compare classifier metrics, confusion matrices,
  feature importance, and Isolation Forest evaluation.
- **Data** - upload a monitoring CSV and inspect recently stored records.

## Data and model inputs

The application expects ten numeric monitoring features:

| Feature | Meaning |
| --- | --- |
| `rainfall_mm` | Rainfall amount |
| `displacement_mm` | Cumulative displacement |
| `displacement_rate` | Displacement rate |
| `crack_width_mm` | Current crack width |
| `crack_change_mm` | Change in crack width |
| `slope_angle_deg` | Slope angle |
| `rock_strength_mpa` | Rock strength |
| `fracture_density` | Fracture density |
| `soil_moisture` | Soil moisture value |
| `previous_incidents` | Previous incident count |

The synthetic dataset is
[`dataset/mine_monitoring_data.csv`](dataset/mine_monitoring_data.csv). It
contains timestamps, zone identifiers and names, synthetic coordinates,
monitoring readings, and optional synthetic risk labels.

The model training notebook is
[`notebooks/MineGuard_AI_Model_Training.ipynb`](notebooks/MineGuard_AI_Model_Training.ipynb).
It creates the classifier `.pkl` files, Isolation Forest artifact, and
`results/model_metadata.json` used by the backend. The metadata contains the
feature list, model metrics, feature importance, training statistics, and
training information.

## Architecture and request flow

```text
React dashboard
    -> Flask API (/api)
    -> validation and ModelService
    -> Random Forest / XGBoost / Decision Tree
    -> Isolation Forest and rule-based warnings
    -> SQLite persistence
```

- `backend/app.py` creates the Flask application, serves the built React
  frontend, initializes SQLite, and loads model artifacts once.
- `backend/routes.py` exposes the API endpoints and handles uploads,
  predictions, anomaly detection, alerts, summaries, and simulations.
- `backend/services.py` validates readings, runs the models, builds
  explanations, and creates alerts.
- `backend/models_db.py` defines the SQLite models for zones, monitoring
  records, predictions, alerts, and simulation history.
- `backend/seed.py` loads the synthetic CSV and creates initial predictions.
- `frontend/src/` contains the React dashboard and API client.

## API overview

The Flask API is served under `/api`:

| Endpoint | Purpose |
| --- | --- |
| `GET /api/health` | Backend, database, model, and zone health |
| `GET /api/zones` | Zones with latest reading and prediction |
| `GET /api/zones/<zone_id>` | Zone details, recent predictions, and alerts |
| `GET /api/summary` | Dashboard risk and alert totals |
| `GET /api/monitoring/history/<zone_id>` | Historical readings for one zone |
| `GET /api/monitoring/records` | Latest stored monitoring records |
| `POST /api/monitoring/upload` | Validate and import a monitoring CSV |
| `POST /api/predict` | Run a risk prediction |
| `POST /api/detect-anomaly` | Run Isolation Forest anomaly detection |
| `POST /api/simulate` | Run a what-if simulation against a baseline |
| `POST /api/simulate/five-day` | Run the scripted five-day scenarios |
| `GET /api/alerts` | Active alerts and alert history |
| `GET /api/model-comparison` | Metrics and model metadata |

## Project structure

```text
dataset/       Synthetic monitoring CSV
notebooks/     Model training notebook
models/        Trained .pkl model files
results/       Metadata and evaluation plots
backend/       Flask API, SQLite integration, and tests
frontend/      React dashboard source
render.yaml    Render Blueprint deployment configuration
```

## Local setup

Requirements: Python 3.11 and Node.js 18+.

```powershell
cd "D:\v\protocol - hackathon\MineGuard-AI"
py -3.11 -m venv --system-site-packages .venv311
.venv311\Scripts\python.exe -m pip install flask flask-cors flask-sqlalchemy pandas numpy joblib scikit-learn xgboost pytest

cd frontend
npm.cmd install
```

The repository currently does not include `backend/requirements.txt`, so the
command above installs the backend packages directly. `render.yaml` expects a
`backend/requirements.txt` file for Render builds; add one before using that
deployment configuration.

## Run locally

Terminal 1:

```powershell
cd "D:\v\protocol - hackathon\MineGuard-AI\backend"
..\.venv311\Scripts\python.exe app.py
```

`python app.py` automatically runs `npm install` and `npm run build` when
`frontend/dist` is missing. You only need the separate frontend terminal when
you want Vite hot-reload.

Terminal 2:

```powershell
cd "D:\v\protocol - hackathon\MineGuard-AI\frontend"
npm.cmd run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`.

The backend runs on `http://127.0.0.1:5000`. Its `/api/health` endpoint reports
whether the database and model artifacts loaded successfully.

## Tests

Run the backend API tests from the project root:

```powershell
.venv311\Scripts\python.exe -m pytest backend\tests
```

The tests cover prediction validation, anomaly detection, zone history,
alert generation, CSV upload behavior, model metadata, simulations, and the
missing-model error path.

## Render deployment

Push the project to GitHub, create a Render Blueprint, and select this repository. Render uses `render.yaml` to install dependencies, build the frontend, and start Flask with Gunicorn.

The free Render filesystem is temporary, so SQLite data may reset during restarts or redeployments.

## Configuration

Backend configuration is defined in `backend/config.py` and can be overridden
with environment variables:

- `ARTIFACT_DIR` - directory containing model `.pkl` files.
- `RESULTS_DIR` - directory containing `model_metadata.json`.
- `DATASET_PATH` - synthetic CSV used for automatic database seeding.
- `FRONTEND_DIST` - built frontend directory.
- `DATABASE_URL` - SQLAlchemy database URL.
- `SELECTED_MODEL` - classifier used for the primary risk result.
- `AUTO_SEED` - whether to seed SQLite when it is empty.

The frontend uses `VITE_API_URL` when configured; otherwise it calls `/api`
on the same origin.

## Important limitations

- The dataset, zone names, coordinates, and labels are synthetic.
- Model scores are uncalibrated and should not be interpreted as probabilities.
- The rule thresholds are illustrative, not engineering limits.
- An anomaly flag means statistically unusual relative to training data; it
  does not mean a rockfall will occur.
- The classifiers and anomaly detector require the notebook-generated model
  artifacts and metadata.
- The free Render filesystem is ephemeral, so SQLite data can reset.

## Safety notice

This project uses synthetic data and is not validated for real mine-safety decisions.
