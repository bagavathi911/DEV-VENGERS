from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
db = SQLAlchemy()
iso = lambda d: d.isoformat() if d else None


class MineZone(db.Model):
    __tablename__ = "mine_zones"
    zone_id = db.Column(db.String(16), primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    latitude = db.Column(db.Float, nullable=False)    # SYNTHETIC
    longitude = db.Column(db.Float, nullable=False)   # SYNTHETIC
    records = db.relationship("MonitoringRecord", backref="zone", lazy=True)

    def to_dict(self):
        return {"zone_id": self.zone_id, "zone_name": self.name, "latitude": self.latitude,
                "longitude": self.longitude, "coordinates_synthetic": True}


class MonitoringRecord(db.Model):
    __tablename__ = "monitoring_records"
    __table_args__ = (db.UniqueConstraint("zone_id", "timestamp"),)
    id = db.Column(db.Integer, primary_key=True)
    zone_id = db.Column(db.String(16), db.ForeignKey("mine_zones.zone_id"), index=True, nullable=False)
    timestamp = db.Column(db.DateTime, index=True, nullable=False)
    rainfall_mm = db.Column(db.Float); displacement_mm = db.Column(db.Float)
    displacement_rate = db.Column(db.Float); crack_width_mm = db.Column(db.Float)
    crack_change_mm = db.Column(db.Float); slope_angle_deg = db.Column(db.Float)
    rock_strength_mpa = db.Column(db.Float); fracture_density = db.Column(db.Float)
    soil_moisture = db.Column(db.Float); previous_incidents = db.Column(db.Float)
    risk_label = db.Column(db.String(8))  # synthetic ground-truth label from the dataset (optional)

    def to_dict(self):
        from services import FEATURES
        d = {"id": self.id, "zone_id": self.zone_id, "timestamp": iso(self.timestamp), "risk_label": self.risk_label}
        d.update({f: getattr(self, f) for f in FEATURES})
        return d


class Prediction(db.Model):
    __tablename__ = "predictions"
    id = db.Column(db.Integer, primary_key=True)
    zone_id = db.Column(db.String(16), db.ForeignKey("mine_zones.zone_id"), index=True, nullable=False)
    record_id = db.Column(db.Integer, db.ForeignKey("monitoring_records.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reading_time = db.Column(db.DateTime)
    source = db.Column(db.String(16))  # seed | upload | api
    readings = db.Column(db.JSON); predictions = db.Column(db.JSON); scores = db.Column(db.JSON)
    selected_risk = db.Column(db.String(8)); anomaly = db.Column(db.Boolean); anomaly_score = db.Column(db.Float)

    def to_dict(self):
        return {"id": self.id, "zone_id": self.zone_id, "reading_time": iso(self.reading_time),
                "created_at": iso(self.created_at), "source": self.source, "predictions": self.predictions,
                "scores": self.scores, "selected_risk": self.selected_risk, "is_anomaly": self.anomaly,
                "anomaly_score": self.anomaly_score}


class Alert(db.Model):
    __tablename__ = "alerts"
    id = db.Column(db.Integer, primary_key=True)
    zone_id = db.Column(db.String(16), db.ForeignKey("mine_zones.zone_id"), index=True, nullable=False)
    zone_name = db.Column(db.String(64))
    risk_classification = db.Column(db.String(16))
    reading_time = db.Column(db.DateTime); created_at = db.Column(db.DateTime, default=datetime.utcnow)
    readings = db.Column(db.JSON); contributing_factors = db.Column(db.JSON)
    model_prediction = db.Column(db.JSON); rule_warnings = db.Column(db.JSON); anomaly = db.Column(db.JSON)
    explanation = db.Column(db.Text); limitations = db.Column(db.Text)
    active = db.Column(db.Boolean, default=True, index=True)

    def to_dict(self):
        return {"alert_id": f"ALT-{self.id:05d}", "zone_id": self.zone_id, "zone_name": self.zone_name,
                "risk_classification": self.risk_classification, "timestamp": iso(self.reading_time),
                "created_at": iso(self.created_at), "readings": self.readings,
                "contributing_factors": self.contributing_factors, "model_prediction": self.model_prediction,
                "rule_based_warnings": self.rule_warnings, "anomaly_detection": self.anomaly,
                "explanation": self.explanation, "limitations": self.limitations, "active": self.active}


class SimulationHistory(db.Model):
    __tablename__ = "simulation_history"
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    kind = db.Column(db.String(16))  # what_if | five_day
    scenario = db.Column(db.String(32)); day = db.Column(db.Integer)
    inputs = db.Column(db.JSON); result = db.Column(db.JSON)

    def to_dict(self):
        return {"id": self.id, "created_at": iso(self.created_at), "kind": self.kind, "scenario": self.scenario,
                "day": self.day, "inputs": self.inputs, "result": self.result}
