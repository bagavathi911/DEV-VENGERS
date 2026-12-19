import json, os
import joblib, numpy as np, pandas as pd
from models_db import db, Prediction, Alert

FEATURES = ["rainfall_mm", "displacement_mm", "displacement_rate", "crack_width_mm", "crack_change_mm",
            "slope_angle_deg", "rock_strength_mpa", "fracture_density", "soil_moisture", "previous_incidents"]
RANGES = {"rainfall_mm": (0, 500), "displacement_mm": (0, 5000), "displacement_rate": (-100, 100),
          "crack_width_mm": (0, 1000), "crack_change_mm": (-50, 50), "slope_angle_deg": (0, 90),
          "rock_strength_mpa": (0, 300), "fracture_density": (0, 50), "soil_moisture": (0, 1),
          "previous_incidents": (0, 100)}
MODELS = ["random_forest", "xgboost", "decision_tree"]
LIMITATIONS = ("Synthetic-data educational prototype; not validated for real mine safety. Model scores are "
               "uncalibrated and are not guaranteed probabilities. An anomaly flag means 'statistically unusual', "
               "not 'rockfall will occur'. Do not use for operational, evacuation or worker-safety decisions.")


class ModelsUnavailable(Exception):
    pass


def validate_readings(d):
    out, errs = {}, []
    for f in FEATURES:
        v = d.get(f) if isinstance(d, dict) else None
        if v is None or isinstance(v, bool) or not isinstance(v, (int, float)) or not np.isfinite(v):
            errs.append(f"'{f}' is required and must be a finite number"); continue
        lo, hi = RANGES[f]
        if not lo <= v <= hi:
            errs.append(f"'{f}' must be between {lo} and {hi}"); continue
        out[f] = float(v)
    if "previous_incidents" in out and out["previous_incidents"] != int(out["previous_incidents"]):
        errs.append("'previous_incidents' must be a whole number")
    return out, errs


class ModelService:
    def __init__(self, directory, selected="random_forest", results_directory=None):
        self.selected, self.error, self.models, self.iso, self.meta = selected, None, {}, None, None
        try:
            metadata_directory = results_directory or directory
            with open(os.path.join(metadata_directory, "model_metadata.json")) as fh:
                self.meta = json.load(fh)
            self.models = {n: joblib.load(os.path.join(directory, f"{n}.pkl")) for n in MODELS}
            self.iso = joblib.load(os.path.join(directory, "isolation_forest.pkl"))
            assert self.meta["features"] == FEATURES, "feature mismatch between metadata and backend"
        except Exception as e:  # missing/corrupt artifacts: never fake results
            self.models, self.iso, self.meta = {}, None, None
            self.error = (f"Model artifacts unavailable in '{directory}' ({e}). Run notebooks/"
                          "MineGuard_AI_Model_Training.ipynb in Google Colab, download MineGuard_AI_Models.zip "
                          "and extract model .pkl files into models/.")

    @property
    def loaded(self):
        return self.error is None

    def require(self):
        if not self.loaded:
            raise ModelsUnavailable(self.error)

    def run(self, rows):
        """rows: list of dicts of the 10 features. Returns one enriched result dict per row."""
        self.require()
        X = pd.DataFrame(rows)[FEATURES].astype(float)
        classes = self.meta["class_labels"]
        res = [{"predictions": {}, "scores": {}} for _ in rows]
        for n, m in self.models.items():
            p, pr = m.predict(X), m.predict_proba(X)
            for i in range(len(rows)):
                res[i]["predictions"][n] = classes[int(p[i])]
                res[i]["scores"][n] = {c: round(float(pr[i][k]), 4) for k, c in enumerate(classes)}
        flag, sc = self.iso.predict(X) == -1, self.iso.decision_function(X)
        for i, r in enumerate(res):
            r["selected_model"], r["risk"] = self.selected, r["predictions"][self.selected]
            r["anomaly"] = {"is_anomaly": bool(flag[i]), "score": round(float(sc[i]), 4),
                            "label": "Anomaly" if flag[i] else "Normal",
                            "unusual_features": self.unusual(rows[i])}
            r["contributing_features"] = self.contributions(rows[i])
            r["rule_based_warnings"] = rule_warnings(rows[i])
            r["explanation"] = self.explain(r)
        return res

    def stats(self, f):
        return self.meta["feature_stats"][f]

    def unusual(self, row):
        out = []
        for f in FEATURES:
            s = self.stats(f); v = row.get(f)
            if v is None or (isinstance(v, float) and np.isnan(v)) or s["std"] == 0: continue
            z = (v - s["mean"]) / s["std"]
            if abs(z) > 3:
                out.append({"feature": f, "value": v, "z_score": round(z, 2), "training_mean": round(s["mean"], 3)})
        return sorted(out, key=lambda x: -abs(x["z_score"]))

    def contributions(self, row, top=4):
        imp = self.meta["feature_importance"][self.selected]
        out = []
        for f in FEATURES:
            v = row.get(f); s = self.stats(f)
            if v is None or (isinstance(v, float) and np.isnan(v)): continue
            z = (v - s["mean"]) / (s["std"] or 1)
            out.append({"feature": f, "value": v, "importance": round(imp[f], 4), "deviation_z": round(z, 2),
                        "contribution": round(imp[f] * min(abs(z), 5), 4)})
        return sorted(out, key=lambda x: -x["contribution"])[:top]

    def explain(self, r):
        top = ", ".join(c["feature"] for c in r["contributing_features"][:3])
        txt = (f"Model-based: {r['selected_model']} classifies this reading as {r['risk']} risk (uncalibrated "
               f"score). Largest contributors (importance x deviation from training mean): {top}. ")
        w = r["rule_based_warnings"]
        txt += ("Rule-based warnings: " + "; ".join(w) + ". ") if w else "No rule-based warnings. "
        txt += ("Isolation Forest flags this reading as statistically unusual; this alone does not indicate a rockfall."
                if r["anomaly"]["is_anomaly"] else "Isolation Forest finds the reading within the normal range.")
        return txt


def rule_warnings(row, rules=None):
    from flask import current_app
    R = rules or current_app.config["RULES"]; w = []
    g = lambda k: row.get(k)
    if g("displacement_rate") is not None and g("displacement_rate") > R["displacement_rate"]:
        w.append(f"displacement rate {g('displacement_rate'):.2f} mm/day above {R['displacement_rate']}")
    if g("crack_change_mm") is not None and g("crack_change_mm") > R["crack_change_mm"]:
        w.append(f"crack widening {g('crack_change_mm'):.2f} mm above {R['crack_change_mm']}")
    if g("rainfall_mm") is not None and g("rainfall_mm") > R["rainfall_mm"]:
        w.append(f"rainfall {g('rainfall_mm'):.0f} mm above {R['rainfall_mm']}")
    if g("soil_moisture") is not None and g("soil_moisture") > R["soil_moisture"]:
        w.append(f"soil moisture {g('soil_moisture'):.2f} above {R['soil_moisture']}")
    if g("displacement_mm") is not None and g("displacement_mm") > R["displacement_mm"]:
        w.append(f"cumulative displacement {g('displacement_mm'):.0f} mm above {R['displacement_mm']}")
    if g("rock_strength_mpa") is not None and g("rock_strength_mpa") < R["rock_strength_mpa_below"]:
        w.append(f"weak rock ({g('rock_strength_mpa'):.0f} MPa)")
    return w


def build_alert(zone_id, zone_name, readings, res, ts):
    """Return alert kwargs if the model, rules or anomaly detector warrants one, else None."""
    if not (res["risk"] in ("Medium", "High") or res["anomaly"]["is_anomaly"] or len(res["rule_based_warnings"]) >= 4):
        return None
    return dict(zone_id=zone_id, zone_name=zone_name, risk_classification=f"{res['risk']} Risk", reading_time=ts,
                readings=readings, contributing_factors=res["contributing_features"],
                model_prediction={"selected_model": res["selected_model"], "predictions": res["predictions"],
                                  "scores": res["scores"]},
                rule_warnings=res["rule_based_warnings"], anomaly=res["anomaly"],
                explanation=res["explanation"], limitations=LIMITATIONS, active=True)


def persist_result(zone, readings, res, ts, record=None, source="api", alert=True):
    p = Prediction(zone_id=zone.zone_id, record_id=record.id if record else None, reading_time=ts, source=source,
                   readings=readings, predictions=res["predictions"], scores=res["scores"],
                   selected_risk=res["risk"], anomaly=res["anomaly"]["is_anomaly"],
                   anomaly_score=res["anomaly"]["score"])
    db.session.add(p)
    a = None
    if alert:
        Alert.query.filter_by(zone_id=zone.zone_id, active=True).update({"active": False})
        data = build_alert(zone.zone_id, zone.name, readings, res, ts)
        if data:
            a = Alert(**data); db.session.add(a)
    db.session.flush()
    return p, a


def clean_row(rec):
    return {f: (None if pd.isna(getattr(rec, f)) else float(getattr(rec, f))) for f in FEATURES}
