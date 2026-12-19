import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pytest
from app import create_app
from seed import seed_database

GOOD = {"rainfall_mm": 10, "displacement_mm": 20, "displacement_rate": 0.5, "crack_width_mm": 1.5,
        "crack_change_mm": 0.05, "slope_angle_deg": 45, "rock_strength_mpa": 50, "fracture_density": 3,
        "soil_moisture": 0.3, "previous_incidents": 1}
RISKY = {**GOOD, "rainfall_mm": 90, "displacement_mm": 120, "displacement_rate": 3.5, "crack_width_mm": 6,
         "crack_change_mm": 0.7, "slope_angle_deg": 55, "rock_strength_mpa": 25, "soil_moisture": 0.5,
         "previous_incidents": 3}


@pytest.fixture(scope="session")
def app(tmp_path_factory):
    a = create_app({"TESTING": True, "AUTO_SEED": False,
                    "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path_factory.mktemp('db') / 't.db'}"})
    with a.app_context():
        seed_database(a, keep_days=20)
    return a


@pytest.fixture
def client(app): return app.test_client()
