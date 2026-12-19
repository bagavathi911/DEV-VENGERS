import { MapContainer, TileLayer, CircleMarker, Popup } from "react-leaflet";
import { api } from "../services/api"; import useApi from "../hooks/useApi";
import { Gate, Badge, RISK, Card } from "../components/ui";
export default function MapPage() {
  const { data, loading, error } = useApi(api.zones);
  return <Gate loading={loading} error={error}>{data && (<Card title="Mine zone risk map">
    <p className="text-xs text-amber-700 mb-2">All coordinates and zone names are synthetic (illustrative location only).</p>
    <MapContainer center={[data.reduce((a, z) => a + z.latitude, 0) / data.length, data.reduce((a, z) => a + z.longitude, 0) / data.length]} zoom={15}>
      <TileLayer attribution="&copy; OpenStreetMap contributors" url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" />
      {data.map((z) => { const p = z.latest_prediction, r = z.latest_reading; return (
        <CircleMarker key={z.zone_id} center={[z.latitude, z.longitude]} radius={11}
          pathOptions={{ color: RISK[p?.selected_risk] || RISK.none, fillOpacity: 0.8 }}>
          <Popup><b>{z.zone_name}</b> ({z.zone_id})<br /><Badge risk={p?.selected_risk} />{p?.is_anomaly && " anomaly"}
            {r && <div className="text-xs mt-1">Rain {r.rainfall_mm ?? "-"} mm<br />Displacement {r.displacement_mm ?? "-"} mm ({r.displacement_rate} mm/d)<br />
              Crack {r.crack_width_mm ?? "-"} mm<br />RF/XGB/DT: {p ? Object.values(p.predictions).join(" / ") : "-"}</div>}</Popup>
        </CircleMarker>); })}
    </MapContainer></Card>)}</Gate>;
}
