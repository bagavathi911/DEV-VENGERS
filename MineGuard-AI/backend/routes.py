import os
from datetime import datetime
import pandas as pd
from flask import Blueprint, jsonify, request, current_app
from sqlalchemy import func, text
from models_db import db, MineZone, MonitoringRecord, Prediction, Alert, SimulationHistory
from services import (FEATURES, RANGES, validate_readings, persist_result, clean_row, ModelsUnavailable)

api = Blueprint("api", __name__, url_prefix="/api")
ml = lambda: current_app.extensions["ml"]
err = lambda msg, code=400, **kw: (jsonify({"error": msg, **kw}), code)


@api.errorhandler(ModelsUnavailable)
def _no_models(e): return err(str(e), 503)


def _body():
    d = request.get_json(silent=True)
    return d if isinstance(d, dict) else None


def _latest_preds():
    sub = db.session.query(func.max(Prediction.id)).group_by(Prediction.zone_id).subquery()
    return {p.zone_id: p for p in Prediction.query.filter(Prediction.id.in_(sub)).all()}


def _latest_records():
    sub = db.session.query(func.max(MonitoringRecord.id)).group_by(MonitoringRecord.zone_id).subquery()
    return {r.zone_id: r for r in MonitoringRecord.query.filter(MonitoringRecord.id.in_(sub)).all()}


def _zone_dict(z, rec, pred):
    d = z.to_dict()
    d["latest_reading"] = rec.to_dict() if rec else None
    d["latest_prediction"] = pred.to_dict() if pred else None
    return d


@api.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1")); dbs = "ok"
    except Exception as e:
        dbs = f"error: {e}"
    m = ml()
    return jsonify({"backend": "ok", "database": dbs, "models_loaded": m.loaded, "model_error": m.error,
                    "available_models": list(m.models) + (["isolation_forest"] if m.iso else []),
                    "selected_model": m.selected, "zones_in_db": MineZone.query.count()})


@api.get("/zones")
def zones():
    recs, preds = _latest_records(), _latest_preds()
    return jsonify([_zone_dict(z, recs.get(z.zone_id), preds.get(z.zone_id))
                    for z in MineZone.query.order_by(MineZone.zone_id)])


@api.get("/zones/<zone_id>")
def zone_detail(zone_id):
    z = db.session.get(MineZone, zone_id)
    if not z: return err(f"Zone '{zone_id}' not found", 404)
    recs, preds = _latest_records(), _latest_preds()
    d = _zone_dict(z, recs.get(zone_id), preds.get(zone_id))
    d["recent_predictions"] = [p.to_dict() for p in Prediction.query.filter_by(zone_id=zone_id)
                               .order_by(Prediction.id.desc()).limit(14)]
    d["alerts"] = [a.to_dict() for a in Alert.query.filter_by(zone_id=zone_id).order_by(Alert.id.desc()).limit(10)]
    return jsonify(d)


@api.get("/monitoring/history/<zone_id>")
def history(zone_id):
    if not db.session.get(MineZone, zone_id): return err(f"Zone '{zone_id}' not found", 404)
    limit = min(request.args.get("limit", 180, type=int), 1000)
    rows = (MonitoringRecord.query.filter_by(zone_id=zone_id).order_by(MonitoringRecord.timestamp.desc())
            .limit(limit).all())[::-1]
    return jsonify({"zone_id": zone_id, "count": len(rows), "records": [r.to_dict() for r in rows]})


@api.get("/monitoring/records")
def records():
    limit = min(request.args.get("limit", 50, type=int), 500)
    rows = MonitoringRecord.query.order_by(MonitoringRecord.id.desc()).limit(limit).all()
    return jsonify({"total": MonitoringRecord.query.count(), "records": [r.to_dict() for r in rows]})


@api.post("/monitoring/upload")
def upload():
    f = request.files.get("file")
    if not f or not f.filename.lower().endswith(".csv"):
        return err("Upload a .csv file in form field 'file'")
    try:
        df = pd.read_csv(f)
    except Exception as e:
        return err(f"Could not parse CSV: {e}")
    required = ["timestamp", "zone_id"] + FEATURES
    missing = [c for c in required if c not in df.columns]
    if missing: return err("CSV is missing required columns", missing_columns=missing)
    errors, new = [], []
    seen = set()
    for i, r in df.iterrows():
        line = i + 2
        ts = pd.to_datetime(r["timestamp"], errors="coerce")
        zid = str(r["zone_id"]).strip() if pd.notna(r["zone_id"]) else ""
        if pd.isna(ts) or not zid:
            errors.append(f"line {line}: invalid timestamp or zone_id"); continue
        vals, bad = {}, None
        for c in FEATURES:
            v = pd.to_numeric(r[c], errors="coerce")
            if pd.isna(v):
                if pd.notna(r[c]) and str(r[c]).strip() != "": bad = f"'{c}' is not numeric"; break
                vals[c] = None; continue
            if not RANGES[c][0] <= v <= RANGES[c][1]: bad = f"'{c}'={v} outside {RANGES[c]}"; break
            vals[c] = float(v)
        if bad: errors.append(f"line {line}: {bad}"); continue
        zone = db.session.get(MineZone, zid)
        if not zone:
            if not all(c in df.columns and pd.notna(r[c]) for c in ("zone_name", "latitude", "longitude")):
                errors.append(f"line {line}: new zone '{zid}' needs zone_name, latitude, longitude"); continue
            zone = MineZone(zone_id=zid, name=str(r["zone_name"]), latitude=float(r["latitude"]),
                            longitude=float(r["longitude"]))
            db.session.add(zone); db.session.flush()
        key = (zid, ts.to_pydatetime())
        if key in seen or MonitoringRecord.query.filter_by(zone_id=zid, timestamp=key[1]).first():
            errors.append(f"line {line}: duplicate (zone, timestamp) skipped"); continue
        seen.add(key)
        label = r["risk_label"] if "risk_label" in df.columns and r["risk_label"] in ("Low", "Medium", "High") else None
        rec = MonitoringRecord(zone_id=zid, timestamp=key[1], risk_label=label, **vals)
        db.session.add(rec); new.append((zone, rec, vals))
    db.session.flush()
    created, warning = 0, None
    if new and ml().loaded:
        latest = {}
        for z, rec, v in new:
            if z.zone_id not in latest or rec.timestamp > latest[z.zone_id][1].timestamp: latest[z.zone_id] = (z, rec, v)
        for z, rec, v in latest.values():
            res = ml().run([v])[0]; persist_result(z, v, res, rec.timestamp, rec, "upload"); created += 1
    elif new:
        warning = ml().error
    db.session.commit()
    return jsonify({"rows_in_file": len(df), "inserted": len(new), "rejected_or_skipped": len(errors),
                    "errors": errors[:25], "predictions_created": created, "warning": warning,
                    "preview": df.head(10).where(df.head(10).notna(), None).to_dict("records")}), (201 if new else 200)


def _predict_payload():
    d = _body()
    if d is None: return None, None, err("JSON body required")
    readings, errs = validate_readings(d.get("readings", d))
    if errs: return None, None, err("Invalid input", details=errs, status=400)
    return d, readings, None


@api.post("/predict")
def predict():
    d, readings, e = _predict_payload()
    if e: return e
    zone = None
    if d.get("zone_id"):
        zone = db.session.get(MineZone, d["zone_id"])
        if not zone: return err(f"Zone '{d['zone_id']}' not found", 404)
    res = ml().run([readings])[0]
    ts = datetime.utcnow()
    out = {**res, "readings": readings, "timestamp": ts.isoformat(), "zone_id": d.get("zone_id"),
           "risk_classification": f"{res['risk']} Risk", "score_note": "Scores are uncalibrated, not probabilities."}
    if zone:
        p, a = persist_result(zone, readings, res, ts, source="api")
        db.session.commit(); out["prediction_id"] = p.id; out["alert"] = a.to_dict() if a else None
    return jsonify(out)


@api.post("/detect-anomaly")
def detect_anomaly():
    d, readings, e = _predict_payload()
    if e: return e
    a = ml().run([readings])[0]["anomaly"]
    a["explanation"] = ("Statistically unusual vs. training data (Isolation Forest); not by itself a rockfall indicator."
                        if a["is_anomaly"] else "Within the normal range of the training data.")
    return jsonify({**a, "readings": readings, "timestamp": datetime.utcnow().isoformat()})


@api.get("/alerts")
def alerts():
    q = Alert.query
    if request.args.get("active") in ("1", "true"): q = q.filter_by(active=True)
    rows = q.order_by(Alert.id.desc()).limit(min(request.args.get("limit", 200, type=int), 500)).all()
    return jsonify({"active": [a.to_dict() for a in rows if a.active],
                    "history": [a.to_dict() for a in rows if not a.active]})


@api.get("/model-comparison")
def comparison():
    m = ml(); m.require()
    return jsonify({"classifiers": m.meta["metrics"], "isolation_forest": m.meta["isolation_forest"],
                    "feature_importance": m.meta["feature_importance"], "training_info": m.meta["training_info"],
                    "class_labels": m.meta["class_labels"], "caveat": m.meta["caveat"],
                    "disclaimer": m.meta["disclaimer"]})


@api.post("/simulate")
def simulate():
    d, readings, e = _predict_payload()
    if e: return e
    res = ml().run([readings])[0]
    out = {**res, "readings": readings, "risk_classification": f"{res['risk']} Risk"}
    if d.get("zone_id") and (rec := _latest_records().get(d["zone_id"])):
        base_readings = clean_row(rec); base = ml().run([base_readings])[0]
        changed = [{"feature": f, "baseline": base_readings[f], "simulated": readings[f]}
                   for f in FEATURES if base_readings[f] is None or abs(base_readings[f] - readings[f]) > 1e-9]
        out["baseline"] = {"readings": base_readings, "predictions": base["predictions"], "risk": base["risk"],
                           "is_anomaly": base["anomaly"]["is_anomaly"]}
        out["changed_inputs"] = changed
        out["change_explanation"] = (
            f"Baseline (latest reading) risk is {base['risk']}; with the modified inputs the {res['selected_model']} "
            f"model gives {res['risk']}." + (f" Changed: {', '.join(c['feature'] for c in changed)}." if changed else
                                              " No inputs were changed."))
    db.session.add(SimulationHistory(kind="what_if", scenario=d.get("zone_id"), inputs=readings,
                                     result={k: out[k] for k in ("predictions", "risk", "anomaly")}))
    db.session.commit()
    return jsonify(out)


def _scn(rain, disp, rate, crack, cchg, slope, strength, frac, moist, inc):
    return [dict(zip(FEATURES, [rain[i], disp[i], rate[i], crack[i], cchg[i], slope, strength, frac, moist[i], inc]))
            for i in range(5)]


# Scenario INPUTS only; risk classes and anomaly flags come from the trained models.
SCENARIOS = {
    "Zone A": ("stable", _scn([2, 3, 1, 2, 2], [5.0, 5.1, 5.2, 5.3, 5.4], [.08] * 5, [.6, .6, .61, .61, .62],
                              [.01, 0, .01, 0, .01], 36, 70, 1.0, [.2, .21, .2, .2, .21], 0)),
    "Zone B": ("increasing", _scn([10, 25, 40, 55, 70], [22, 25, 30, 38, 50], [.6, 1.0, 1.5, 2.3, 3.5],
                                  [1.8, 2.0, 2.3, 2.7, 3.3], [.1, .2, .3, .4, .6], 48, 42, 3.5,
                                  [.3, .34, .38, .43, .48], 1)),
    "Zone C": ("anomalous", _scn([2, 2, 3, 1, 2], [8, 8.1, 26, 26.2, 26.4], [.1, .1, 17.9, .2, .2],
                                 [.8, .8, 3.2, 3.2, 3.3], [.01, 0, 2.4, 0, .1], 40, 60, 1.5, [.2] * 5, 0)),
}


@api.post("/simulate/five-day")
def five_day():
    out = []
    for name, (kind, days) in SCENARIOS.items():
        results = ml().run(days)
        for i, (r, rd) in enumerate(zip(results, days), 1):
            db.session.add(SimulationHistory(kind="five_day", scenario=name, day=i, inputs=rd,
                                             result={k: r[k] for k in ("predictions", "risk", "anomaly")}))
        out.append({"zone": name, "scenario": kind, "synthetic": True,
                    "days": [{"day": i, "readings": rd, "result": r} for i, (rd, r) in enumerate(zip(days, results), 1)]})
    db.session.commit()
    return jsonify({"zones": out, "note": "Inputs are scripted; all classifications come from the trained models."})


@api.get("/summary")
def summary():
    preds = _latest_preds()
    counts = {"Low": 0, "Medium": 0, "High": 0}
    for p in preds.values(): counts[p.selected_risk] += 1
    return jsonify({"total_zones": MineZone.query.count(), "low_risk_zones": counts["Low"],
                    "medium_risk_zones": counts["Medium"], "high_risk_zones": counts["High"],
                    "zones_without_prediction": MineZone.query.count() - len(preds),
                    "anomaly_count": sum(1 for p in preds.values() if p.anomaly),
                    "active_alerts": Alert.query.filter_by(active=True).count(),
                    "recent_alerts": [a.to_dict() for a in Alert.query.order_by(Alert.id.desc()).limit(5)]})
