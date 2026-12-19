import { useState } from "react"; import { api } from "../services/api"; import useApi from "../hooks/useApi";
import { Gate, Card, Badge } from "../components/ui";
function A({ a }) {
  const [o, setO] = useState(false);
  return <div className="border-t py-2 text-sm"><div className="flex gap-3 items-center cursor-pointer" onClick={() => setO(!o)}>
    <Badge risk={a.risk_classification.split(" ")[0]} /><b>{a.zone_name}</b><span className="text-slate-500">{a.alert_id} | {a.timestamp?.slice(0, 16).replace("T", " ")}</span>
    {a.anomaly_detection.is_anomaly && <span className="text-purple-700">anomaly</span>}</div>
    {o && <div className="mt-2 space-y-1 bg-slate-50 p-3 rounded">
      <p><b>Explanation:</b> {a.explanation}</p>
      <p><b>Model prediction:</b> {Object.entries(a.model_prediction.predictions).map(([m, p]) => `${m}: ${p}`).join(", ")}</p>
      <p><b>Contributing factors:</b> {a.contributing_factors.map((c) => `${c.feature}=${c.value}`).join(", ")}</p>
      <p><b>Rule-based warnings:</b> {a.rule_based_warnings.join("; ") || "none"}</p>
      <p><b>Readings:</b> {Object.entries(a.readings).map(([k, v]) => `${k}=${v}`).join(", ")}</p>
      <p className="text-xs text-slate-500"><b>Limitations:</b> {a.limitations}</p></div>}</div>;
}
export default function Alerts() {
  const { data, loading, error } = useApi(api.alerts);
  return <Gate loading={loading} error={error}>{data && (<div className="grid lg:grid-cols-2 gap-4 items-start">
    <Card title={`Active alerts (${data.active.length})`}>{data.active.map((a) => <A key={a.alert_id} a={a} />)}{!data.active.length && <p className="text-sm text-slate-500">None.</p>}</Card>
    <Card title="Alert history (superseded)">{data.history.map((a) => <A key={a.alert_id} a={a} />)}{!data.history.length && <p className="text-sm text-slate-500">None yet.</p>}</Card></div>)}</Gate>;
}
