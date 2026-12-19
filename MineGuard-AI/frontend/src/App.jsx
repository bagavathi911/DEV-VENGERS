import { useState } from "react";
import { LayoutDashboard, Map, LineChart, Brain, ScanSearch, Bell, GitCompare, Database, CalendarDays, SlidersHorizontal, Mountain } from "lucide-react";
import Overview from "./pages/Overview"; import MapPage from "./pages/MapPage"; import Analytics from "./pages/Analytics"; import Predict from "./pages/Predict";
import Anomaly from "./pages/Anomaly"; import Alerts from "./pages/Alerts"; import Models from "./pages/Models"; import Data from "./pages/Data"; import Simulation from "./pages/Simulation";
const PAGES = [["Overview", LayoutDashboard, () => <Overview />], ["Risk Map", Map, () => <MapPage />], ["Analytics", LineChart, () => <Analytics />],
  ["AI Prediction", Brain, () => <Predict mode="predict" />], ["What-if", SlidersHorizontal, () => <Predict mode="whatif" />], ["Anomalies", ScanSearch, () => <Anomaly />],
  ["Alerts", Bell, () => <Alerts />], ["5-Day Simulation", CalendarDays, () => <Simulation />], ["Model Comparison", GitCompare, () => <Models />], ["Data", Database, () => <Data />]];
export default function App() {
  const [i, setI] = useState(0); const [, Icon, render] = PAGES[i];
  return <div className="flex min-h-screen">
    <aside className="w-56 bg-slate-900 text-slate-200 p-3 shrink-0"><div className="flex items-center gap-2 font-bold text-white mb-4 px-2"><Mountain size={20} /> MineGuard AI</div>
      {PAGES.map(([n, I], k) => <button key={n} onClick={() => setI(k)} className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-left ${k === i ? "bg-slate-700" : "hover:bg-slate-800"}`}><I size={16} />{n}</button>)}</aside>
    <div className="flex-1 min-w-0"><header className="bg-white border-b px-6 py-3 flex items-center gap-2"><Icon size={18} /><h1 className="font-semibold">{PAGES[i][0]}</h1>
      <span className="ml-auto text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded px-2 py-1">Educational prototype - synthetic data - not for real safety decisions</span></header>
      <main className="p-6">{render()}</main></div></div>;
}
