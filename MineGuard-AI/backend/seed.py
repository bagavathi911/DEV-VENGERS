"""Load the synthetic dataset into SQLite and create predictions/alerts with the trained models."""
import pandas as pd
from models_db import db, MineZone, MonitoringRecord
from services import FEATURES, clean_row, persist_result


def seed_database(app, csv_path=None, keep_days=None, predict_days=14):
    csv_path = csv_path or app.config["DATASET_PATH"]
    df = pd.read_csv(csv_path, parse_dates=["timestamp"])
    if keep_days:
        df = df[df.timestamp > df.timestamp.max() - pd.Timedelta(days=keep_days)]
    ml = app.extensions["ml"]
    zones = {}
    for z, g in df.groupby("zone_id"):
        r = g.iloc[0]
        zones[z] = MineZone(zone_id=z, name=r.zone_name, latitude=float(r.latitude), longitude=float(r.longitude))
    db.session.add_all(zones.values())
    recs = []
    for r in df.sort_values(["zone_id", "timestamp"]).itertuples():
        d = {f: (None if pd.isna(getattr(r, f)) else float(getattr(r, f))) for f in FEATURES}
        recs.append(MonitoringRecord(zone_id=r.zone_id, timestamp=r.timestamp.to_pydatetime(),
                                     risk_label=r.risk_label, **d))
    db.session.add_all(recs); db.session.flush()
    n = 0
    if ml.loaded:
        cutoff = df.timestamp.max() - pd.Timedelta(days=predict_days - 1)
        tail = [r for r in recs if r.timestamp >= cutoff.to_pydatetime()]
        results = ml.run([clean_row(r) for r in tail])
        last = {}
        for r in tail: last[r.zone_id] = max(last.get(r.zone_id, r.timestamp), r.timestamp)
        for r, res in zip(tail, results):
            persist_result(zones[r.zone_id], clean_row(r), res, r.timestamp, record=r, source="seed",
                           alert=(r.timestamp == last[r.zone_id])); n += 1
    db.session.commit()
    return {"zones": len(zones), "records": len(recs), "predictions": n}


if __name__ == "__main__":
    from app import create_app
    app = create_app({"AUTO_SEED": False})
    with app.app_context():
        if MineZone.query.count():
            print("Database already seeded. Delete backend/mineguard.db to reseed.")
        else:
            print(seed_database(app))
