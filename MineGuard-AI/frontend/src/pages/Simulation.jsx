import { useState } from "react"; import { api } from "../services/api"; import useApi from "../hooks/useApi";
import { Gate, Card, Badge, Plot, Btn } from "../components/ui";
export default function Simulation() {
  const { data, loading, error, reload } = useApi(api.fiveDay); const [day, setDay] = useState(1);
  return <Gate loading={loading} error={error}>{data && (<div className="space-y-4">
    <Card><div className="flex items-center gap-3"><Btn onClick={() => setDay(Math.max(1, day - 1))} disabled={day === 1}>Previous</Btn>
      {[1, 2, 3, 4, 5].map((d) => <button key={d} onClick={() => setDay(d)} className={`w-9 h-9 rounded-full border ${d === day ? "bg-slate-800 text-white" : "bg-white"}`}>{d}</button>)}
      <Btn onClick={() => setDay(Math.min(5, day + 1))} disabled={day === 5}>Next</Btn><Btn className="bg-sky-700 ml-auto" onClick={reload}>Re-run models</Btn></div>
      <p className="text-xs text-slate-500 mt-2">Scripted synthetic readings for 3 zones; all risk classes and anomaly flags come from the trained models.</p></Card>
    <div className="grid lg:grid-cols-3 gap-4">{data.zones.map((z) => { const cur = z.days[day - 1], r = cur.result, vis = z.days.slice(0, day), x = vis.map((q) => `Day ${q.day}`);
      return <Card key={z.zone} title={`${z.zone} (${z.scenario})`}><div className="flex gap-2 items-center mb-2"><Badge risk={r.risk} /><span className={`text-sm ${r.anomaly.is_anomaly ? "text-purple-700 font-semibold" : "text-slate-500"}`}>{r.anomaly.label}</span></div>
        <p className="text-xs">RF {r.predictions.random_forest} | XGB {r.predictions.xgboost} | DT {r.predictions.decision_tree}</p>
        <p className="text-xs mt-1">Rain {cur.readings.rainfall_mm} mm, displ. {cur.readings.displacement_mm} mm ({cur.readings.displacement_rate}/d), crack {cur.readings.crack_width_mm} mm, moisture {cur.readings.soil_moisture}</p>
        <Plot h={200} data={[{ x, y: vis.map((q) => q.readings.displacement_mm), name: "displacement mm", mode: "lines+markers" }, { x, y: vis.map((q) => q.readings.rainfall_mm), name: "rain mm", type: "bar" }]} />
        <p className="text-xs text-slate-600">{r.explanation}</p>
        {(r.risk !== "Low" || r.anomaly.is_anomaly) && <p className="text-xs font-semibold text-red-700 mt-1">Alert condition met on this day.</p>}</Card>; })}</div></div>)}</Gate>;
}
