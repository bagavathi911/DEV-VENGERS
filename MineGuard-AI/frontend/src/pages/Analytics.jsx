import { useState } from "react"; import { api } from "../services/api"; import useApi from "../hooks/useApi";
import { Gate, Card, Plot, Select, zoneOptions, RISK } from "../components/ui";
export default function Analytics() {
  const z = useApi(api.zones); const [id, setId] = useState("Z01");
  const h = useApi(() => api.history(id), [id]);
  const x = h.data?.records.map((r) => r.timestamp.slice(0, 10)), col = (k) => h.data?.records.map((r) => r[k]);
  return <Gate loading={z.loading} error={z.error}>{z.data && (<div className="space-y-4">
    <Select value={id} onChange={setId} options={zoneOptions(z.data)} />
    <Gate loading={h.loading} error={h.error}>{h.data && (<div className="grid lg:grid-cols-2 gap-4">
      <Card title="Rainfall (mm)"><Plot data={[{ x, y: col("rainfall_mm"), type: "bar", marker: { color: "#0ea5e9" } }]} /></Card>
      <Card title="Displacement (mm) & rate"><Plot data={[{ x, y: col("displacement_mm"), name: "displacement mm", mode: "lines" },
        { x, y: col("displacement_rate"), name: "rate mm/day", mode: "lines", yaxis: "y2" }]}
        layout={{ yaxis2: { overlaying: "y", side: "right" } }} /></Card>
      <Card title="Crack width & change (mm)"><Plot data={[{ x, y: col("crack_width_mm"), name: "width", mode: "lines" },
        { x, y: col("crack_change_mm"), name: "change", mode: "lines", yaxis: "y2" }]} layout={{ yaxis2: { overlaying: "y", side: "right" } }} /></Card>
      <Card title="Zone comparison: latest displacement rate"><Plot data={[{ x: z.data.map((q) => q.zone_name), y: z.data.map((q) => q.latest_reading?.displacement_rate),
        type: "bar", marker: { color: z.data.map((q) => RISK[q.latest_prediction?.selected_risk] || RISK.none) } }]} /></Card>
    </div>)}</Gate></div>)}</Gate>;
}
