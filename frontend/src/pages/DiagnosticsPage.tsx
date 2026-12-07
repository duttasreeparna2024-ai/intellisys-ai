import React, { useEffect, useState } from "react";
import {
  AlertCircle,
  BrainCircuit,
  CheckCircle2,
  Download,
  Loader2,
  Play,
  Sparkles,
  Wrench,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useTelemetry } from "../contexts/SystemTelemetryContext";
import { api } from "../services/api";

const PIPELINE_STEPS = [
  "Collecting OS Kernel & Hardware Telemetry",
  "Engineering Temporal & Contention Features",
  "Running XGBoost + Isolation Forest + Autoencoder",
  "Computing Exact TreeSHAP Feature Attributions",
];

export const DiagnosticsPage: React.FC = () => {
  const { notify, refreshNow } = useTelemetry();
  const [running, setRunning] = useState(false);
  const [activeStep, setActiveStep] = useState(-1);
  const [result, setResult] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);

  const loadHistory = () => {
    api.getDiagnosticsHistory().then(setHistory).catch(() => {});
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleRunDiagnosis = async () => {
    setRunning(true);
    setActiveStep(0);
    try {
      for (let i = 0; i < PIPELINE_STEPS.length; i++) {
        setActiveStep(i);
        await new Promise((r) => setTimeout(r, 260));
      }
      const res = await api.runDiagnostics();
      setResult(res);
      loadHistory();
      notify("success", "AI Root-Cause Diagnosis Complete", `Primary: ${res.primary_bottleneck.replace(/_/g, " ")}`);
    } catch (e: any) {
      notify("error", "Diagnostic Pipeline Error", e.message);
    } finally {
      setRunning(false);
      setActiveStep(-1);
    }
  };

  const handleQuickFix = async (category: string) => {
    const map: Record<string, string[]> = {
      ram_pressure: ["purge_standby_ram", "clear_temp"],
      cpu_bottleneck: ["disable_startup", "apply_power_profile"],
      disk_io_bottleneck: ["flush_disk_queue"],
      thermal_limitation: ["apply_power_profile"],
      excessive_background: ["disable_startup", "purge_standby_ram"],
      multiple_bottlenecks: ["purge_standby_ram", "apply_power_profile", "flush_disk_queue"],
    };
    const keys = map[category] || ["apply_power_profile"];
    try {
      const opt = await api.executeOptimization(keys, true);
      notify("success", "Remediation Executed", `Health Score improved by ${opt.health_delta >= 0 ? "+" : ""}${opt.health_delta} pts`);
      await refreshNow();
      await handleRunDiagnosis();
    } catch (e: any) {
      notify("error", "Fix Failed", e.message);
    }
  };

  return (
    <div className="space-y-6">
      {/* Hero Panel */}
      <div className="glass-card rounded-2xl p-6 border-violet-500/25">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex items-center gap-2 text-violet-300 text-xs font-mono uppercase tracking-wider">
              <BrainCircuit className="w-4 h-4" /> Explainable AI Root-Cause Engine (TreeSHAP)
            </div>
            <h1 className="text-2xl font-bold text-white">Why Is My Computer Slow?</h1>
            <p className="text-xs text-slate-400 max-w-2xl">
              Executes multi-class XGBoost bottleneck classification, Isolation Forest anomaly scoring, Self-Supervised reconstruction error, and exact TreeSHAP feature attribution.
            </p>
          </div>
          <div className="flex items-center gap-2.5">
            <button
              onClick={handleRunDiagnosis}
              disabled={running}
              className="px-5 py-3 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-600 hover:from-violet-500 hover:to-cyan-500 text-white text-xs font-bold flex items-center gap-2 shadow-glowViolet transition disabled:opacity-60"
            >
              {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
              {running ? "Analyzing System..." : "RUN COMPLETE AI DIAGNOSTIC"}
            </button>
            {result && (
              <a
                href="/api/reports/root_cause_diagnosis?format=pdf"
                className="px-3.5 py-3 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-200 flex items-center gap-1.5"
              >
                <Download className="w-4 h-4" /> PDF
              </a>
            )}
          </div>
        </div>

        {/* Animated Pipeline Stepper */}
        <div className="mt-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {PIPELINE_STEPS.map((step, i) => {
            const done = !running && result !== null ? true : activeStep > i;
            const active = running && activeStep === i;
            return (
              <div
                key={step}
                className={`rounded-xl px-3.5 py-2.5 border text-xs flex items-center gap-2.5 transition ${
                  active
                    ? "bg-violet-500/20 border-violet-400 text-white"
                    : done
                    ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                    : "bg-slate-900/60 border-slate-800 text-slate-500"
                }`}
              >
                {done ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <Sparkles className="w-4 h-4 shrink-0" />}
                <span className="truncate">{step}</span>
              </div>
            );
          })}
        </div>
      </div>

      {result && (
        <>
          {/* Primary Verdict + TreeSHAP Chart */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            <div className="lg:col-span-5 glass-card rounded-2xl p-5 space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-mono px-2.5 py-1 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
                  {result.data_origin} • {result.model_version}
                </span>
                <span className="mono-num text-xs text-slate-400">
                  Confidence: {(result.confidence * 100).toFixed(1)}%
                </span>
              </div>

              <div>
                <div className="text-xs uppercase tracking-wider text-slate-400">Primary Verdict</div>
                <h2 className="text-xl font-bold text-white mt-1">
                  {result.findings?.[0]?.title || result.primary_bottleneck}
                </h2>
              </div>

              <div className="grid grid-cols-3 gap-2.5">
                <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-3">
                  <div className="text-[10px] text-slate-400 uppercase">Anomaly Score</div>
                  <div className="mono-num text-base font-bold text-amber-300 mt-1">{result.anomaly_score}</div>
                </div>
                <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-3">
                  <div className="text-[10px] text-slate-400 uppercase">Uncertainty</div>
                  <div className="mono-num text-base font-bold text-slate-200 mt-1">
                    {(result.uncertainty * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-3">
                  <div className="text-[10px] text-slate-400 uppercase">SSL AE MSE</div>
                  <div className="mono-num text-base font-bold text-violet-300 mt-1">
                    {result.self_supervised_mse ?? "N/A"}
                  </div>
                </div>
              </div>

              <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-3.5 text-xs text-slate-400 leading-relaxed">
                <strong className="text-slate-200">Limitations:</strong> {result.limitations}
              </div>
            </div>

            {/* TreeSHAP Feature Attribution Chart */}
            <div className="lg:col-span-7 glass-card rounded-2xl p-5">
              <div className="flex items-center justify-between mb-3">
                <div>
                  <h3 className="text-sm font-semibold text-white">Exact TreeSHAP Feature Contributions (%)</h3>
                  <p className="text-xs text-slate-400">Shapley additive impact explaining why the classifier selected this verdict</p>
                </div>
                <span className="text-[11px] font-mono text-violet-300">Booster pred_contribs</span>
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={result.shap_contributions.slice(0, 8)}
                    layout="vertical"
                    margin={{ left: 30, right: 20 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                    <XAxis type="number" tick={{ fill: "#64748B", fontSize: 10 }} unit="%" />
                    <YAxis type="category" dataKey="feature" width={130} tick={{ fill: "#CBD5E1", fontSize: 11 }} />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#0F172A", border: "1px solid rgba(139,92,246,0.3)", borderRadius: 12, fontSize: 12 }}
                    />
                    <Bar dataKey="impact_percent" name="Attribution Impact %" radius={[0, 6, 6, 0]}>
                      {result.shap_contributions.slice(0, 8).map((entry: any, idx: number) => (
                        <Cell key={idx} fill={entry.shap_value >= 0 ? "#8B5CF6" : "#06B6D4"} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Actionable Root-Cause Resolution Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {result.findings.map((f: any) => (
              <div key={f.rank} className="glass-card rounded-2xl p-5 flex flex-col justify-between gap-4">
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-mono text-slate-400">RANK #{f.rank} • {f.reasoning_type}</span>
                    <span
                      className={`text-[10px] font-mono px-2 py-0.5 rounded border ${
                        f.severity === "CRITICAL"
                          ? "bg-red-500/20 text-red-300 border-red-500/40"
                          : f.severity === "WARNING"
                          ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
                          : "bg-emerald-500/20 text-emerald-300 border-emerald-500/40"
                      }`}
                    >
                      {(f.probability * 100).toFixed(1)}% PROB
                    </span>
                  </div>
                  <h3 className="text-sm font-bold text-white">{f.title}</h3>
                  <ul className="space-y-1 text-xs text-slate-300 font-mono bg-slate-950/60 p-3 rounded-xl border border-slate-800">
                    {f.evidence.map((ev: string, i: number) => (
                      <li key={i}>• {ev}</li>
                    ))}
                  </ul>
                  <p className="text-xs text-slate-400 leading-relaxed">{f.why_it_matters}</p>
                </div>

                <div className="pt-2 border-t border-slate-800 flex items-center justify-between gap-2">
                  <span className="text-[11px] text-cyan-300 truncate">{f.recommended_action}</span>
                  {f.category !== "normal" && (
                    <button
                      onClick={() => handleQuickFix(f.category)}
                      className="shrink-0 px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold flex items-center gap-1 transition"
                    >
                      <Wrench className="w-3.5 h-3.5" /> Fix Issue
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </>
      )}

      {/* Persisted Diagnostic History */}
      <div className="glass-card rounded-2xl p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-cyan-400" /> Diagnostic Session History (SQLite Persisted)
        </h3>
        {history.length === 0 ? (
          <p className="text-xs text-slate-400">Run your first AI Root-Cause Diagnostic above to record a session.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 font-mono">
                  <th className="py-2 pr-4">ID</th>
                  <th className="py-2 pr-4">Origin</th>
                  <th className="py-2 pr-4">Scenario</th>
                  <th className="py-2 pr-4">Primary Verdict</th>
                  <th className="py-2 pr-4">Confidence</th>
                  <th className="py-2 pr-4">Timestamp</th>
                  <th className="py-2">Action</th>
                </tr>
              </thead>
              <tbody>
                {history.map((h) => (
                  <tr key={h.id} className="border-b border-slate-800/60 hover:bg-slate-900/40">
                    <td className="py-2.5 pr-4 font-mono text-slate-300">#{h.id}</td>
                    <td className="py-2.5 pr-4 font-mono text-cyan-300">{h.data_origin}</td>
                    <td className="py-2.5 pr-4 text-slate-300">{h.scenario_name}</td>
                    <td className="py-2.5 pr-4 font-semibold text-white">{h.primary_bottleneck}</td>
                    <td className="py-2.5 pr-4 font-mono">{(h.confidence * 100).toFixed(1)}%</td>
                    <td className="py-2.5 pr-4 font-mono text-slate-400">{new Date(h.created_at).toLocaleString()}</td>
                    <td className="py-2.5">
                      <button
                        onClick={() => api.getDiagnosticDetail(h.id).then(setResult)}
                        className="text-cyan-400 hover:underline font-medium"
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
