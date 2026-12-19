import { api } from "../services/api"; import useApi from "../hooks/useApi";
import { Stat, Card, Gate, Badge, RISK, d10 } from "../components/ui";
export default function Overview() {
  const s = useApi(api.summary), h = useApi(api.health);
  return <Gate loading={s.loading || h.loading} error={s.error || h.error}>{s.data && h.data && (
    <div className="space-y-4">
      {!h.data.models_loaded && <div className="bg-red-50 border border-red-300 p-3 rounded text-sm">{h.data.model_error}</div>}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
        <Stat label="Total zones" value={s.data.total_zones} />
        <Stat label="Low risk" value={s.data.low_risk_zones} color={RISK.Low} />
        <Stat label="Medium risk" value={s.data.medium_risk_zones} color={RISK.Medium} />
        <Stat label="High risk" value={s.data.high_risk_zones} color={RISK.High} />
        <Stat label="Anomalies" value={s.data.anomaly_count} color="#7c3aed" /></div>
      <Card title={`Recent alerts (${s.data.active_alerts} active)`}>
        {s.data.recent_alerts.length === 0 && <p className="text-sm text-slate-500">No alerts.</p>}
        {s.data.recent_alerts.map((a) => (
          <div key={a.alert_id} className="border-t py-2 text-sm flex gap-3 items-center">
            <Badge risk={a.risk_classification.split(" ")[0]} /><b>{a.zone_name}</b><span className="text-slate-500">{d10(a.timestamp)}</span>
            <span className="text-slate-600 truncate">{a.anomaly_detection.is_anomaly ? "Anomaly flagged. " : ""}{a.rule_based_warnings.join("; ")}</span></div>))}
      </Card>
      <Card><p className="text-xs text-slate-500">Models: {h.data.available_models.join(", ")} | Database: {h.data.database} | Selected: {h.data.selected_model}.
        Educational prototype on synthetic data; not for real mine-safety decisions.</p></Card>
    </div>)}</Gate>;
}
