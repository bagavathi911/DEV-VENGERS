const BASE = import.meta.env.VITE_API_URL || "/api";
async function req(path, opts) {
  let r;
  try { r = await fetch(BASE + path, opts); } catch { throw new Error("Cannot reach the backend. Is Flask running on port 5000?"); }
  let j = null; try { j = await r.json(); } catch { /* non-JSON */ }
  if (!r.ok) throw new Error(j?.error ? j.error + (j.details ? ": " + j.details.join("; ") : "") : r.statusText);
  return j;
}
const post = (p, b) => req(p, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(b) });
export const api = {
  health: () => req("/health"), zones: () => req("/zones"), zone: (id) => req(`/zones/${id}`),
  history: (id, n = 180) => req(`/monitoring/history/${id}?limit=${n}`), records: (n = 30) => req(`/monitoring/records?limit=${n}`),
  summary: () => req("/summary"), alerts: () => req("/alerts"), comparison: () => req("/model-comparison"),
  predict: (b) => post("/predict", b), simulate: (b) => post("/simulate", b), anomaly: (b) => post("/detect-anomaly", b),
  fiveDay: () => post("/simulate/five-day", {}),
  upload: (file) => { const f = new FormData(); f.append("file", file); return req("/monitoring/upload", { method: "POST", body: f }); },
};
