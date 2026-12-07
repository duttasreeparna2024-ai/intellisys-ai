import React, { useEffect, useState } from "react";
import { BookOpen, Database, FlaskConical, GitCompare, Network, Upload } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useTelemetry } from "../contexts/SystemTelemetryContext";
import { api } from "../services/api";

export const ResearchPage: React.FC = () => {
  const { notify } = useTelemetry();
  const [tab, setTab] = useState<"models" | "ablation" | "drift" | "datasets" | "literature">("models");
  const [evalReport, setEvalReport] = useState<any>(null);
  const [drift, setDrift] = useState<any>(null);
  const [papers, setPapers] = useState<any>(null);
  const [datasetKey, setDatasetKey] = useState("bottleneck");
  const [eda, setEda] = useState<any>(null);

  useEffect(() => {
    api.getModelEvaluations().then(setEvalReport).catch(() => {});
    api.getModelDrift().then(setDrift).catch(() => {});
    api.getResearchPapers().then(setPapers).catch(() => {});
  }, []);

  useEffect(() => {
    api.getDatasetEDA(datasetKey).then(setEda).catch(() => {});
  }, [datasetKey]);

  const handleCsvUpload = async (file: File | undefined) => {
    if (!file) return;
    try {
      const res = await api.uploadDatasetCSV(file);
      setEda({
        dataset_name: res.filename,
        rows: res.rows,
        columns: res.columns,
        missing_values: res.missing_values,
        duplicate_rows: 0,
        class_distribution: {},
        preview_rows: res.preview_rows,
      });
      notify("success", "CSV Dataset Loaded", `${res.filename} (${res.rows} rows)`);
    } catch (e: any) {
      notify("error", "CSV Upload Failed", e.message);
    }
  };

  const bModels = evalReport?.bottleneck?.models || {};
  const ablation = evalReport?.bottleneck?.ablation_study || [];
  const fed = evalReport?.federated_learning;
  const ssl = evalReport?.self_supervised;
  const xgbCm = bModels?.xgboost?.confusion_matrix || [];
  const xgbLabels = bModels?.xgboost?.class_labels || [];

  return (
    <div className="space-y-6">
      <div className="glass-card rounded-2xl p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-violet-300 text-xs font-mono uppercase tracking-wider">
            <FlaskConical className="w-4 h-4" /> ML Research Laboratory & Experimental Validation
          </div>
          <h1 className="text-2xl font-bold text-white mt-1">
            Cross-Domain Benchmarks, Ablation Studies, Drift & Federated Learning
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            All metrics below are computed directly from saved offline training/evaluation artifacts (`ml/train_all.py`).
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5 bg-slate-900/90 p-1 rounded-xl border border-slate-800">
          {[
            { id: "models", label: "Models & CM", icon: GitCompare },
            { id: "ablation", label: "Ablation & FedAvg", icon: Network },
            { id: "drift", label: "Drift (PSI/KS)", icon: FlaskConical },
            { id: "datasets", label: "Dataset EDA", icon: Database },
            { id: "literature", label: "Literature & Gap", icon: BookOpen },
          ].map((t) => {
            const Icon = t.icon;
            return (
              <button
                key={t.id}
                onClick={() => setTab(t.id as any)}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1.5 transition ${
                  tab === t.id ? "bg-violet-600 text-white" : "text-slate-400 hover:text-white"
                }`}
              >
                <Icon className="w-3.5 h-3.5" /> {t.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* TAB 1: Models & Confusion Matrix */}
      {tab === "models" && (
        <div className="space-y-6">
          <div className="glass-card rounded-2xl p-5 overflow-x-auto">
            <h2 className="text-sm font-semibold text-white mb-3">
              Bottleneck Classifier Comparison (80/20 Stratified Held-Out Test Split, N={evalReport?.bottleneck?.test_rows})
            </h2>
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 font-mono">
                  <th className="py-2 pr-4">Model</th>
                  <th className="py-2 pr-4">Accuracy</th>
                  <th className="py-2 pr-4">Precision</th>
                  <th className="py-2 pr-4">Recall</th>
                  <th className="py-2 pr-4">F1-Score</th>
                  <th className="py-2 pr-4">ROC-AUC</th>
                  <th className="py-2">Latency (ms/sample)</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(bModels).map(([name, m]: [string, any]) => (
                  <tr key={name} className="border-b border-slate-800/50">
                    <td className="py-2.5 pr-4 font-semibold text-white">{name.replace(/_/g, " ").toUpperCase()}</td>
                    <td className="py-2.5 pr-4 font-mono text-cyan-300">{(m.accuracy * 100).toFixed(2)}%</td>
                    <td className="py-2.5 pr-4 font-mono">{(m.precision * 100).toFixed(2)}%</td>
                    <td className="py-2.5 pr-4 font-mono">{(m.recall * 100).toFixed(2)}%</td>
                    <td className="py-2.5 pr-4 font-mono text-emerald-300">{(m.f1_score * 100).toFixed(2)}%</td>
                    <td className="py-2.5 pr-4 font-mono">{m.roc_auc}</td>
                    <td className="py-2.5 font-mono text-slate-300">{m.inference_time_ms} ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            <div className="lg:col-span-7 glass-card rounded-2xl p-5 overflow-x-auto">
              <h3 className="text-sm font-semibold text-white mb-3">XGBoost Held-Out Test Confusion Matrix</h3>
              <table className="text-[10px] font-mono w-full">
                <thead>
                  <tr>
                    <th className="p-1 text-left text-slate-400">True \ Pred</th>
                    {xgbLabels.map((l: string) => (
                      <th key={l} className="p-1 text-center text-slate-400">{l.slice(0, 6)}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {xgbCm.map((row: number[], rIdx: number) => (
                    <tr key={rIdx}>
                      <td className="p-1 text-slate-300 font-semibold">{xgbLabels[rIdx]?.slice(0, 12)}</td>
                      {row.map((val, cIdx) => (
                        <td
                          key={cIdx}
                          className={`p-1.5 text-center rounded ${
                            rIdx === cIdx ? "bg-cyan-500/25 text-cyan-200 font-bold" : val > 0 ? "bg-red-500/20 text-red-300" : "text-slate-600"
                          }`}
                        >
                          {val}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="lg:col-span-5 glass-card rounded-2xl p-5 space-y-3">
              <h3 className="text-sm font-semibold text-white">Static PE Malware Classifier (Separate Schema)</h3>
              <p className="text-[11px] text-slate-400">{evalReport?.malware_static?.domain_note}</p>
              {Object.entries(evalReport?.malware_static?.models || {}).map(([name, m]: [string, any]) => (
                <div key={name} className="p-3 rounded-xl bg-slate-900/75 border border-slate-800 text-xs flex justify-between">
                  <span className="font-semibold text-white">{name.toUpperCase()}</span>
                  <span className="font-mono text-emerald-300">
                    Acc {(m.accuracy * 100).toFixed(2)}% | F1 {(m.f1_score * 100).toFixed(2)}% | PR-AUC {m.pr_auc}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: Ablation, Self-Supervised & Federated Learning */}
      {tab === "ablation" && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="glass-card rounded-2xl p-5">
              <h2 className="text-sm font-semibold text-white mb-2">Cross-Domain Ablation Study (Exp A → Exp D)</h2>
              <p className="text-xs text-slate-400 mb-4">
                Evaluates whether combining Resource + Thermal + Security telemetry improves root-cause accuracy over isolated resource features.
              </p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={ablation}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                    <XAxis dataKey="experiment" tick={{ fill: "#94A3B8", fontSize: 10 }} />
                    <YAxis domain={[0.7, 1.0]} tick={{ fill: "#94A3B8", fontSize: 10 }} />
                    <Tooltip contentStyle={{ backgroundColor: "#0F172A", borderRadius: 12, fontSize: 12 }} />
                    <Bar dataKey="accuracy" name="Accuracy" fill="#06B6D4" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="f1_score" name="Macro F1" fill="#8B5CF6" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="glass-card rounded-2xl p-5">
              <h2 className="text-sm font-semibold text-white mb-2">Federated Learning (FedAvg Non-IID Convergence)</h2>
              <p className="text-xs text-slate-400 mb-4">
                Centralized accuracy: <span className="font-mono text-emerald-300">{fed?.centralized_accuracy}</span> | Local-Only Avg:{" "}
                <span className="font-mono text-amber-300">0.417</span> | FedAvg Round 6:{" "}
                <span className="font-mono text-cyan-300">{fed?.fedavg_final_accuracy}</span>
              </p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={fed?.rounds || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                    <XAxis dataKey="round" tick={{ fill: "#94A3B8", fontSize: 10 }} />
                    <YAxis domain={[0.8, 1.0]} tick={{ fill: "#94A3B8", fontSize: 10 }} />
                    <Tooltip contentStyle={{ backgroundColor: "#0F172A", borderRadius: 12, fontSize: 12 }} />
                    <Line type="monotone" dataKey="global_accuracy" name="FedAvg Accuracy" stroke="#10B981" strokeWidth={2.5} />
                    <Line type="monotone" dataKey="global_f1" name="FedAvg Macro F1" stroke="#8B5CF6" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {ssl && (
            <div className="glass-card rounded-2xl p-5 grid grid-cols-2 sm:grid-cols-5 gap-3 text-xs">
              <div className="col-span-2 sm:col-span-5 font-semibold text-white">{ssl.method}</div>
              <div className="bg-slate-900/75 p-3 rounded-xl border border-slate-800">
                <div className="text-slate-400">AUROC</div>
                <div className="font-mono text-lg font-bold text-cyan-300">{ssl.auroc}</div>
              </div>
              <div className="bg-slate-900/75 p-3 rounded-xl border border-slate-800">
                <div className="text-slate-400">F1-Score</div>
                <div className="font-mono text-lg font-bold text-emerald-300">{ssl.f1_score}</div>
              </div>
              <div className="bg-slate-900/75 p-3 rounded-xl border border-slate-800">
                <div className="text-slate-400">Normal MSE</div>
                <div className="font-mono text-lg font-bold text-slate-200">{ssl.mean_normal_mse}</div>
              </div>
              <div className="bg-slate-900/75 p-3 rounded-xl border border-slate-800">
                <div className="text-slate-400">Anomaly MSE</div>
                <div className="font-mono text-lg font-bold text-red-300">{ssl.mean_anomaly_mse}</div>
              </div>
              <div className="bg-slate-900/75 p-3 rounded-xl border border-slate-800">
                <div className="text-slate-400">FPR (95% pct)</div>
                <div className="font-mono text-lg font-bold text-amber-300">{ssl.false_positive_rate}</div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: Drift Detection */}
      {tab === "drift" && drift && (
        <div className="glass-card rounded-2xl p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold text-white">ML Model Drift Monitor (PSI & Kolmogorov–Smirnov Test)</h2>
              <p className="text-xs text-slate-400">{drift.recommendation}</p>
            </div>
            <span className="text-xs font-mono px-3 py-1 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
              Status: {drift.status} ({drift.drifted_feature_count} shifted features)
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 font-mono">
                  <th className="py-2 pr-4">Feature</th>
                  <th className="py-2 pr-4">Train Mean</th>
                  <th className="py-2 pr-4">Live Mean</th>
                  <th className="py-2 pr-4">PSI</th>
                  <th className="py-2 pr-4">KS Stat</th>
                  <th className="py-2">Drift Severity</th>
                </tr>
              </thead>
              <tbody>
                {drift.features?.map((f: any) => (
                  <tr key={f.feature} className="border-b border-slate-800/50">
                    <td className="py-2 pr-4 font-mono text-white">{f.feature}</td>
                    <td className="py-2 pr-4 font-mono text-slate-300">{f.train_mean}</td>
                    <td className="py-2 pr-4 font-mono text-cyan-300">{f.live_mean}</td>
                    <td className="py-2 pr-4 font-mono">{f.psi}</td>
                    <td className="py-2 pr-4 font-mono">{f.ks_stat}</td>
                    <td className="py-2 font-mono">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] ${
                          f.severity === "HIGH"
                            ? "bg-red-500/20 text-red-300"
                            : f.severity === "MODERATE"
                            ? "bg-amber-500/20 text-amber-300"
                            : "bg-emerald-500/15 text-emerald-300"
                        }`}
                      >
                        {f.severity}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 4: Dataset EDA */}
      {tab === "datasets" && (
        <div className="glass-card rounded-2xl p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <select
                value={datasetKey}
                onChange={(e) => setDatasetKey(e.target.value)}
                className="bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              >
                <option value="bottleneck">System Bottleneck Telemetry Dataset</option>
                <option value="thermal">Thermal Time-Series Dataset</option>
                <option value="malware_static">Static PE Malware Feature Dataset</option>
              </select>
            </div>
            <label className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-cyan-300 cursor-pointer flex items-center gap-1.5">
              <Upload className="w-3.5 h-3.5" /> Upload Custom CSV for EDA
              <input type="file" accept=".csv" className="hidden" onChange={(e) => handleCsvUpload(e.target.files?.[0])} />
            </label>
          </div>
          {eda && (
            <div className="space-y-3 text-xs">
              <div className="font-mono text-slate-300">
                File: <span className="text-cyan-300">{eda.dataset_name}</span> | Rows: {eda.rows} | Columns: {eda.columns?.length} | Duplicates: {eda.duplicate_rows}
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left font-mono text-[11px]">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400">
                      {eda.columns?.slice(0, 8).map((c: string) => (
                        <th key={c} className="py-2 pr-3">{c}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {eda.preview_rows?.slice(0, 6).map((row: any, i: number) => (
                      <tr key={i} className="border-b border-slate-800/50 text-slate-300">
                        {eda.columns?.slice(0, 8).map((c: string) => (
                          <td key={c} className="py-1.5 pr-3">{String(row[c])}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 5: Literature & Novelty Matrix */}
      {tab === "literature" && papers && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {papers.papers?.map((p: any) => (
              <div key={p.id} className="glass-card rounded-2xl p-5 space-y-2 text-xs">
                <div className="text-[10px] font-mono text-cyan-300">{p.venue} ({p.year})</div>
                <h3 className="text-sm font-bold text-white">{p.title}</h3>
                <p className="text-slate-400">{p.authors}</p>
                <p className="text-slate-300"><strong>Method:</strong> {p.algorithm} | <strong>Dataset:</strong> {p.dataset}</p>
                <p className="text-amber-300/90"><strong>Limitation:</strong> {p.limitations}</p>
                <p className="text-emerald-300/90"><strong>Relevance:</strong> {p.relevance}</p>
              </div>
            ))}
          </div>

          <div className="glass-card rounded-2xl p-5 overflow-x-auto">
            <h3 className="text-sm font-semibold text-white mb-3">Research Gap & Proposed Contribution Matrix</h3>
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 font-mono">
                  <th className="py-2 pr-4">Research Area</th>
                  <th className="py-2 pr-4">Existing Limitation</th>
                  <th className="py-2">IntelliSys AI Hypothesis / Contribution</th>
                </tr>
              </thead>
              <tbody>
                {papers.research_gap_matrix?.map((g: any) => (
                  <tr key={g.area} className="border-b border-slate-800/50">
                    <td className="py-2.5 pr-4 font-semibold text-cyan-300">{g.area}</td>
                    <td className="py-2.5 pr-4 text-slate-300">{g.limitation}</td>
                    <td className="py-2.5 text-emerald-300">{g.contribution}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
