import os
from pathlib import Path
BASE = Path(__file__).resolve().parent


class Config:
    ARTIFACT_DIR = os.environ.get("ARTIFACT_DIR", str(BASE.parent / "models"))
    RESULTS_DIR = os.environ.get("RESULTS_DIR", str(BASE.parent / "results"))
    DATASET_PATH = os.environ.get("DATASET_PATH", str(BASE.parent / "dataset" / "mine_monitoring_data.csv"))
    FRONTEND_DIST = os.environ.get("FRONTEND_DIST", str(BASE.parent / "frontend" / "dist"))
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", f"sqlite:///{BASE / 'mineguard.db'}")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = str(BASE / "uploads")
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024
    SELECTED_MODEL = os.environ.get("SELECTED_MODEL", "random_forest")
    AUTO_SEED = os.environ.get("AUTO_SEED", "1") == "1"
    # Illustrative rule-based warning thresholds (NOT engineering limits)
    RULES = {"displacement_rate": 1.5, "crack_change_mm": 0.3, "rainfall_mm": 50.0,
             "soil_moisture": 0.40, "displacement_mm": 60.0, "rock_strength_mpa_below": 30.0}
