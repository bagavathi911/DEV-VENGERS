import { useState, useEffect } from "react"; import { api } from "../services/api"; import useApi from "../hooks/useApi";
import { Gate, Card, Plot, Select, zoneOptions, Badge } from "../components/ui";
import { FEATURES_ONLY } from "../components/features";
export default function Anomaly() {
  const z = useApi(api.zones); const [id, setId] = useState("Z01");
  const d = useApi(() => api.zone(id), [id]); const [det, setDet] = useState(null);
  useEffect(() => { setDet(null); const r = z.data?.find((q) => q.zone_id === id)?.latest_reading;
    if (r && !Object.values(FEATURES_ONLY(r)).some((x) => x === null)) api.anomaly(FEATURES_ONLY(r)).then(setDet).catch(() => {}); }, [id, z.data]);
  const rows = z.data ? [...z.data].sort((a, b) => (a.latest_prediction?.anomaly_score ?? 9) - (b.latest_prediction?.anomaly_score ?? 9)) : [];
  const preds = d.data ? [...d.data.recent_predictions].reverse() : [];
  return <Gate loading={z.loading} error={z.error}>{z.data && (<div className="grid lg:grid-cols-2 gap-4">
    <Card title="Zones ranked by anomaly score (lower = more unusual)"><div className="max-h-96 overflow-auto"><table className="w-full text-sm">
      <thead><tr className="text-left text-slate-500"><th>Zone</th><th>Status</th><th>Score</th><th>Risk</th></tr></thead><tbody>
        {rows.map((q) => <tr key={q.zone_id} className="border-t cursor-pointer hover:bg-slate-50" onClick={() => setId(q.zone_id)}>
          <td className="py-1">{q.zone_name}</td><td className={q.latest_prediction?.is_anomaly ? "text-purple-700 font-semibold" : ""}>{q.latest_prediction ? (q.latest_prediction.is_anomaly ? "Anomaly" : "Normal") : "-"}</td>
          <td>{q.latest_prediction?.anomaly_score ?? "-"}</td><td><Badge risk={q.latest_prediction?.selected_risk} /></td></tr>)}</tbody></table></div></Card>
    <div className="space-y-4"><Select value={id} onChange={setId} options={zoneOptions(z.data)} />
      <Card title="Anomaly score trend (recent seeded days)"><Gate loading={d.loading} error={d.error}>
        <Plot h={240} data={[{ x: preds.map((p) => p.reading_time?.slice(0, 10)), y: preds.map((p) => p.anomaly_score), mode: "lines+markers",
          marker: { color: preds.map((p) => (p.is_anomaly ? "#7c3aed" : "#64748b")) } }]} layout={{ shapes: [{ type: "line", x0: 0, x1: 1, xref: "paper", y0: 0, y1: 0, line: { dash: "dot" } }] }} /></Gate></Card>
      <Card title="Latest reading: Isolation Forest result">{det ? (<><p className="text-sm"><b>{det.label}</b> (score {det.score}). {det.explanation}</p>
        {det.unusual_features.map((u) => <p key={u.feature} className="text-sm text-amber-700">{u.feature} = {u.value} (z {u.z_score})</p>)}
        {det.unusual_features.length === 0 && <p className="text-sm text-slate-500">No single feature beyond 3 standard deviations.</p>}</>) : <p className="text-sm text-slate-500">No complete reading available.</p>}
        <p className="text-xs text-slate-500 mt-2">An anomaly means statistically unusual, not that a rockfall will occur.</p></Card></div>
  </div>)}</Gate>;
}
