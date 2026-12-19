import { api } from "../services/api"; import useApi from "../hooks/useApi"; import { Gate, Card, Plot } from "../components/ui";
export default function Models() {
  const { data: m, loading, error } = useApi(api.comparison); const C = ["Low", "Medium", "High"];
  const cols = [["accuracy", "Accuracy"], ["precision_macro", "Precision (macro)"], ["recall_macro", "Recall (macro)"], ["f1_macro", "F1 macro"], ["f1_weighted", "F1 weighted"], ["high_risk_recall", "High-risk recall"]];
  return <Gate loading={loading} error={error}>{m && (<div className="space-y-4">
    <Card title="Classifier comparison (chronological hold-out, synthetic data)"><table className="w-full text-sm"><thead><tr className="text-left text-slate-500"><th>Model</th>{cols.map(([, l]) => <th key={l}>{l}</th>)}</tr></thead>
      <tbody>{Object.entries(m.classifiers).map(([n, v]) => <tr key={n} className="border-t"><td className="py-1">{n}</td>{cols.map(([k]) => <td key={k}>{v[k].toFixed(3)}</td>)}</tr>)}</tbody></table>
      <p className="text-xs text-slate-500 mt-2">{m.caveat}</p></Card>
    <div className="grid lg:grid-cols-3 gap-4">{Object.entries(m.classifiers).map(([n, v]) => (
      <Card key={n} title={`Confusion matrix: ${n}`}><Plot h={260} data={[{ z: v.confusion_matrix, x: C, y: C, type: "heatmap", colorscale: "Blues", showscale: false,
        text: v.confusion_matrix, texttemplate: "%{text}" }]} layout={{ xaxis: { title: "Predicted" }, yaxis: { title: "Actual", autorange: "reversed" } }} /></Card>))}</div>
    <Card title="Feature importance"><Plot data={Object.entries(m.feature_importance).map(([n, f]) => ({ name: n, type: "bar", x: Object.keys(f), y: Object.values(f) }))} layout={{ barmode: "group" }} /></Card>
    <Card title="Isolation Forest"><p className="text-sm">Flagged on test: {(m.isolation_forest.metrics_vs_injected_spikes.flagged_fraction_test * 100).toFixed(1)}% | Recall of injected sensor spikes: {(m.isolation_forest.metrics_vs_injected_spikes.injected_spike_recall * 100).toFixed(0)}% | Precision: {(m.isolation_forest.metrics_vs_injected_spikes.injected_spike_precision * 100).toFixed(0)}% (contamination {m.isolation_forest.contamination}).</p>
      <p className="text-xs text-slate-500 mt-1">Training: {m.training_info.split}; {m.training_info.n_train} train / {m.training_info.n_test} test rows.</p></Card></div>)}</Gate>;
}
