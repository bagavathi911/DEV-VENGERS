import createPlotlyComponent from "react-plotly.js/factory";
import Plotly from "plotly.js-basic-dist-min";
import { Loader2, AlertTriangle } from "lucide-react";
const P = (createPlotlyComponent.default || createPlotlyComponent)(Plotly);
export const RISK = { Low: "#16a34a", Medium: "#f59e0b", High: "#dc2626", none: "#94a3b8" };
export const Plot = ({ data, layout = {}, h = 300 }) => (
  <P data={data} layout={{ autosize: true, margin: { t: 30, l: 50, r: 10, b: 40 }, legend: { orientation: "h" }, ...layout }}
     useResizeHandler style={{ width: "100%", height: h }} config={{ displayModeBar: false }} />);
export const Card = ({ title, children, className = "" }) => (
  <div className={`bg-white rounded-xl shadow-sm border border-slate-200 p-4 ${className}`}>
    {title && <h3 className="font-semibold text-slate-700 mb-3">{title}</h3>}{children}</div>);
export const Badge = ({ risk }) => (
  <span className="px-2 py-0.5 rounded-full text-xs font-semibold text-white" style={{ background: RISK[risk] || RISK.none }}>{risk || "No data"}</span>);
export const Stat = ({ label, value, color = "#0f172a" }) => (
  <Card><div className="text-sm text-slate-500">{label}</div><div className="text-3xl font-bold" style={{ color }}>{value ?? "-"}</div></Card>);
export const Loading = () => <div className="flex items-center gap-2 text-slate-500 p-6"><Loader2 className="animate-spin" size={18} /> Loading...</div>;
export const ErrorBox = ({ error }) => error ? (
  <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-3 flex gap-2 text-sm"><AlertTriangle size={18} />{error}</div>) : null;
export const Gate = ({ loading, error, children }) => loading ? <Loading /> : error ? <ErrorBox error={error} /> : children;
export const Select = ({ value, onChange, options }) => (
  <select className="border rounded-lg px-3 py-2 bg-white" value={value} onChange={(e) => onChange(e.target.value)}>
    {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}</select>);
export const zoneOptions = (zones) => zones.map((z) => ({ value: z.zone_id, label: `${z.zone_id} - ${z.zone_name}` }));
export const Btn = ({ children, ...p }) => (
  <button {...p} className={`px-4 py-2 rounded-lg text-white font-medium disabled:opacity-50 ${p.className || "bg-slate-800 hover:bg-slate-700"}`}>{children}</button>);
export const d10 = (t) => (t ? t.slice(0, 10) : "-");
