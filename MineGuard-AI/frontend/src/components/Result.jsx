import { Card, Badge } from "./ui";
const C = ["Low", "Medium", "High"];
export default function Result({ r }) {
  return (
    <div className="space-y-4">
      <Card title={`Selected model (${r.selected_model}): ${r.risk_classification}`}>
        <table className="w-full text-sm"><thead><tr className="text-left text-slate-500"><th>Model</th><th>Prediction</th>{C.map((c) => <th key={c}>{c} score</th>)}</tr></thead>
          <tbody>{Object.entries(r.predictions).map(([m, p]) => (
            <tr key={m} className="border-t"><td className="py-1">{m}</td><td><Badge risk={p} /></td>
              {C.map((c) => <td key={c}>{(r.scores[m][c] * 100).toFixed(1)}%</td>)}</tr>))}</tbody></table>
        <p className="text-xs text-slate-500 mt-2">Scores are uncalibrated model outputs, not guaranteed probabilities.</p>
      </Card>
      <Card title="Contributing features (importance x deviation from training mean)">
        <ul className="text-sm">{r.contributing_features.map((c) => (
          <li key={c.feature} className="flex justify-between border-t py-1"><span>{c.feature} = {c.value}</span>
            <span className="text-slate-500">z {c.deviation_z} | importance {c.importance}</span></li>))}</ul>
      </Card>
      <Card title="Isolation Forest (unsupervised)">
        <p className="text-sm">Result: <b>{r.anomaly.label}</b> (score {r.anomaly.score}; lower = more unusual)</p>
        {r.anomaly.unusual_features.map((u) => <p key={u.feature} className="text-sm text-amber-700">{u.feature} = {u.value} (z {u.z_score})</p>)}
      </Card>
      {r.rule_based_warnings.length > 0 && <Card title="Rule-based warnings (illustrative thresholds)">
        <ul className="list-disc ml-5 text-sm">{r.rule_based_warnings.map((w) => <li key={w}>{w}</li>)}</ul></Card>}
      {r.change_explanation && <Card title="What changed"><p className="text-sm">{r.change_explanation}</p>
        {r.baseline && <p className="text-sm mt-1">Baseline predictions: {Object.entries(r.baseline.predictions).map(([m, p]) => `${m}: ${p}`).join(", ")}</p>}</Card>}
      <Card title="Explanation"><p className="text-sm">{r.explanation}</p></Card>
    </div>);
}
