import { useEffect, useState } from "react"; import { api } from "../services/api"; import useApi from "../hooks/useApi";
import { Gate, Card, Select, zoneOptions, Btn, ErrorBox } from "../components/ui"; import Result from "../components/Result";
const F = [["rainfall_mm", "Rainfall (mm)"], ["displacement_mm", "Displacement (mm)"], ["displacement_rate", "Displacement rate (mm/day)"],
  ["crack_width_mm", "Crack width (mm)"], ["crack_change_mm", "Crack change (mm)"], ["slope_angle_deg", "Slope angle (deg)"],
  ["rock_strength_mpa", "Rock strength (MPa)"], ["fracture_density", "Fracture density"], ["soil_moisture", "Soil moisture (0-1)"],
  ["previous_incidents", "Previous incidents"]];
export default function Predict({ mode }) {
  const z = useApi(api.zones); const [zid, setZ] = useState(""), [v, setV] = useState({}), [res, setRes] = useState(null),
    [err, setErr] = useState(null), [busy, setBusy] = useState(false);
  const pick = (id) => { setZ(id); const r = z.data.find((q) => q.zone_id === id)?.latest_reading || {};
    setV(Object.fromEntries(F.map(([k]) => [k, r[k] ?? 0]))); setRes(null); setErr(null); };
  useEffect(() => { if (z.data && !zid) pick(z.data[0].zone_id); }, [z.data]); // eslint-disable-line
  const run = async () => { setBusy(true); setErr(null);
    try { const readings = Object.fromEntries(F.map(([k]) => [k, v[k] === "" ? NaN : Number(v[k])]));
      setRes(await (mode === "whatif" ? api.simulate : api.predict)({ zone_id: zid, readings })); }
    catch (e) { setErr(e.message); } finally { setBusy(false); } };
  return <Gate loading={z.loading} error={z.error}>{z.data && zid && (<div className="grid lg:grid-cols-3 gap-4">
    <Card title={mode === "whatif" ? "What-if simulation (nothing is saved)" : "AI risk prediction (saved to history)"}>
      <Select value={zid} onChange={pick} options={zoneOptions(z.data)} />
      <p className="text-xs text-slate-500 my-2">Inputs start from the zone's latest reading. {mode === "whatif" && "Modify values to see how model outputs change vs. the baseline."}</p>
      {F.map(([k, l]) => <label key={k} className="block text-sm mb-2">{l}
        <input type="number" step="any" className="w-full border rounded px-2 py-1" value={v[k]} onChange={(e) => setV({ ...v, [k]: e.target.value })} /></label>)}
      <Btn onClick={run} disabled={busy}>{busy ? "Running..." : mode === "whatif" ? "Run what-if" : "Predict risk"}</Btn>
      <div className="mt-3"><ErrorBox error={err} /></div></Card>
    <div className="lg:col-span-2">{res ? <Result r={res} /> : <Card><p className="text-slate-500 text-sm">Submit readings to run the trained models.</p></Card>}</div>
  </div>)}</Gate>;
}
