import { useState } from "react"; import { api } from "../services/api"; import useApi from "../hooks/useApi";
import { Gate, Card, Btn, ErrorBox } from "../components/ui"; import { FEATURES } from "../components/features";
export default function Data() {
  const rec = useApi(() => api.records(25)); const [file, setFile] = useState(null), [res, setRes] = useState(null), [err, setErr] = useState(null), [busy, setBusy] = useState(false);
  const up = async () => { setBusy(true); setErr(null); setRes(null);
    try { setRes(await api.upload(file)); rec.reload(); } catch (e) { setErr(e.message); } finally { setBusy(false); } };
  return <div className="space-y-4"><Card title="Upload monitoring CSV">
    <p className="text-xs text-slate-500 mb-2">Required columns: timestamp, zone_id, {FEATURES.join(", ")}. New zones also need zone_name, latitude, longitude.</p>
    <input type="file" accept=".csv" onChange={(e) => setFile(e.target.files[0])} /> <Btn onClick={up} disabled={!file || busy}>{busy ? "Uploading..." : "Validate & upload"}</Btn>
    <div className="mt-3"><ErrorBox error={err} /></div>
    {res && <div className="mt-3 text-sm"><p>Inserted <b>{res.inserted}</b> of {res.rows_in_file} rows; rejected/skipped {res.rejected_or_skipped}; predictions created {res.predictions_created}.</p>
      {res.warning && <p className="text-red-600">{res.warning}</p>}{res.errors.map((e) => <p key={e} className="text-red-600">{e}</p>)}</div>}</Card>
    <Card title={`Latest stored records (${rec.data?.total ?? "..."} total)`}><Gate loading={rec.loading} error={rec.error}>{rec.data && (<div className="overflow-auto"><table className="text-xs w-full">
      <thead><tr className="text-left text-slate-500"><th>Zone</th><th>Time</th>{FEATURES.map((f) => <th key={f}>{f}</th>)}</tr></thead>
      <tbody>{rec.data.records.map((r) => <tr key={r.id} className="border-t"><td>{r.zone_id}</td><td>{r.timestamp.slice(0, 10)}</td>{FEATURES.map((f) => <td key={f}>{r[f] ?? "-"}</td>)}</tr>)}</tbody></table></div>)}</Gate></Card></div>;
}
