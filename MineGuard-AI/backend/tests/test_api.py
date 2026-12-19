import io
import pytest
from app import create_app
from conftest import GOOD, RISKY


def test_health(client):
    j = client.get("/api/health").get_json()
    assert j["backend"] == "ok" and j["database"] == "ok" and j["models_loaded"] is True
    assert {"random_forest", "xgboost", "decision_tree", "isolation_forest"} <= set(j["available_models"])


def test_models_loaded_once(app):
    assert app.extensions["ml"].loaded and len(app.extensions["ml"].models) == 3


def test_predict_valid_and_risky(client):
    r = client.post("/api/predict", json=GOOD).get_json()
    assert set(r["predictions"]) == {"random_forest", "xgboost", "decision_tree"}
    assert r["risk"] in ("Low", "Medium", "High") and r["contributing_features"] and r["timestamp"]
    assert client.post("/api/predict", json=RISKY).get_json()["risk"] == "High"


@pytest.mark.parametrize("bad", [{}, {**GOOD, "soil_moisture": 7}, {**GOOD, "rainfall_mm": "x"},
                                 {**GOOD, "previous_incidents": 1.5}])
def test_predict_invalid(client, bad):
    r = client.post("/api/predict", json=bad)
    assert r.status_code == 400 and r.get_json()["details"]


def test_predict_unknown_zone(client):
    assert client.post("/api/predict", json={"zone_id": "NOPE", "readings": GOOD}).status_code == 404


def test_anomaly(client):
    spike = {**GOOD, "displacement_mm": 400, "displacement_rate": 40, "crack_width_mm": 30, "crack_change_mm": 9}
    j = client.post("/api/detect-anomaly", json=spike).get_json()
    assert j["is_anomaly"] is True and j["unusual_features"] and "explanation" in j
    assert client.post("/api/detect-anomaly", json=GOOD).get_json()["label"] in ("Normal", "Anomaly")


def test_zones_history_summary(client):
    zs = client.get("/api/zones").get_json()
    assert len(zs) == 30 and zs[0]["latest_prediction"]["selected_risk"]
    h = client.get("/api/monitoring/history/Z01").get_json()
    assert h["count"] == 20 and h["records"][0]["timestamp"] < h["records"][-1]["timestamp"]
    assert client.get("/api/monitoring/history/NOPE").status_code == 404
    s = client.get("/api/summary").get_json()
    assert s["total_zones"] == 30 and s["low_risk_zones"] + s["medium_risk_zones"] + s["high_risk_zones"] == 30


def test_alert_generation(client):
    r = client.post("/api/predict", json={"zone_id": "Z01", "readings": RISKY}).get_json()
    a = r["alert"]
    for k in ("alert_id", "zone_id", "zone_name", "risk_classification", "timestamp", "readings",
              "contributing_factors", "model_prediction", "anomaly_detection", "explanation", "limitations"):
        assert k in a
    act = client.get("/api/alerts").get_json()["active"]
    assert any(x["alert_id"] == a["alert_id"] for x in act)
    client.post("/api/predict", json={"zone_id": "Z01", "readings": GOOD})  # supersedes
    assert all(x["alert_id"] != a["alert_id"] for x in client.get("/api/alerts").get_json()["active"])


def test_csv_upload(client):
    cols = "timestamp,zone_id,zone_name,latitude,longitude,rainfall_mm,displacement_mm,displacement_rate," \
           "crack_width_mm,crack_change_mm,slope_angle_deg,rock_strength_mpa,fracture_density,soil_moisture," \
           "previous_incidents\n"
    good = "2030-01-01,ZTEST,Test Zone,23.6,86.1,5,10,0.2,1,0.01,40,60,2,0.25,0\n"
    bad = "2030-01-02,ZTEST,Test Zone,23.6,86.1,5,10,0.2,1,0.01,400,60,2,0.25,0\n"
    r = client.post("/api/monitoring/upload", data={"file": (io.BytesIO((cols + good + bad).encode()), "u.csv")},
                    content_type="multipart/form-data")
    j = r.get_json()
    assert r.status_code == 201 and j["inserted"] == 1 and j["rejected_or_skipped"] == 1 and j["predictions_created"] == 1
    assert client.get("/api/monitoring/history/ZTEST").get_json()["count"] == 1
    assert client.post("/api/monitoring/upload", data={"file": (io.BytesIO(b"a,b\n1,2"), "x.csv")},
                       content_type="multipart/form-data").status_code == 400


def test_comparison_uses_real_metadata(client, app):
    j = client.get("/api/model-comparison").get_json()
    assert j["classifiers"]["random_forest"]["accuracy"] == app.extensions["ml"].meta["metrics"]["random_forest"]["accuracy"]


def test_simulate_and_five_day(client):
    s = client.post("/api/simulate", json={"zone_id": "Z02", "readings": RISKY}).get_json()
    assert s["risk"] == "High" and "change_explanation" in s and s["baseline"]
    f = client.post("/api/simulate/five-day").get_json()["zones"]
    assert len(f) == 3 and all(len(z["days"]) == 5 for z in f)
    assert f[0]["days"][-1]["result"]["risk"] == "Low"
    assert f[1]["days"][-1]["result"]["risk"] in ("Medium", "High")
    assert any(d["result"]["anomaly"]["is_anomaly"] for d in f[2]["days"])


def test_missing_models_returns_503_not_fake(tmp_path):
    a = create_app({"TESTING": True, "AUTO_SEED": False, "ARTIFACT_DIR": str(tmp_path / "none"),
                    "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'x.db'}"})
    c = a.test_client()
    assert c.get("/api/health").get_json()["models_loaded"] is False
    for url, m in (("/api/predict", "post"), ("/api/detect-anomaly", "post"), ("/api/model-comparison", "get")):
        r = getattr(c, m)(url, json=GOOD)
        assert r.status_code == 503 and "Colab" in r.get_json()["error"]
