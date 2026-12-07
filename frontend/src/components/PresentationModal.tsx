import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, CheckCircle2, Play, Presentation, RotateCcw, X } from "lucide-react";
import { useTelemetry } from "../contexts/SystemTelemetryContext";
import { api } from "../services/api";

const STAGES = [
  { title: "1. System Overview", route: "/", actionLabel: "Inspect Live Telemetry" },
  { title: "2. AI Digital Twin", route: "/causalmind", actionLabel: "View Virtual Subsystem Graph" },
  { title: "3. Problem Simulation", route: "/simulation", actionLabel: "Inject RAM Pressure (1.2x)" },
  { title: "4. AI Diagnosis", route: "/diagnostics", actionLabel: "Run XGBoost + Isolation Forest" },
  { title: "5. Explainable AI", route: "/diagnostics", actionLabel: "Inspect TreeSHAP Contributions" },
  { title: "6. Predictive Intelligence", route: "/thermal", actionLabel: "Forecast +30s / +60s Thermals" },
  { title: "7. Security Intelligence", route: "/security", actionLabel: "Run Safe Simulated Miner Audit" },
  { title: "8. AI System Doctor", route: "/optimizer", actionLabel: "Review Approved Optimization" },
  { title: "9. Performance Benchmark", route: "/optimizer", actionLabel: "Run Bounded Benchmark Arena" },
  { title: "10. Research Results", route: "/research", actionLabel: "View Ablation & FedAvg Metrics" },
];

export const PresentationModal: React.FC = () => {
  const { presentationOpen, setPresentationOpen, activateScenario, resetScenario, notify } = useTelemetry();
  const [stageIdx, setStageIdx] = useState(0);
  const [stageOutput, setStageOutput] = useState<string>("");
  const navigate = useNavigate();

  if (!presentationOpen) return null;

  const current = STAGES[stageIdx];

  const executeStageDemo = async () => {
    navigate(current.route);
    try {
      if (stageIdx === 2) {
        await activateScenario("ram_pressure", 1.2);
        setStageOutput("Injected deterministic RAM Memory Pressure simulation (clearly tagged SIMULATION DATA).");
      } else if (stageIdx === 3 || stageIdx === 4) {
        const d = await api.runDiagnostics();
        setStageOutput(`Diagnosed ${d.primary_bottleneck} (${(d.confidence * 100).toFixed(1)}% conf); top SHAP: ${d.shap_contributions[0]?.feature}.`);
      } else if (stageIdx === 5) {
        const t = await api.predictThermal("xgboost");
        setStageOutput(`Forecasted +30s: ${t.pred_30s_c}°C, +60s: ${t.pred_60s_c}°C (±${t.uncertainty_c}°C).`);
      } else if (stageIdx === 6) {
        await activateScenario("simulated_cryptominer", 1.0);
        const s = await api.runSecurityScan("quick");
        setStageOutput(`Simulated cryptominer audit finished: ${s.findings_count} finding(s) flagged safely.`);
      } else if (stageIdx === 7) {
        const opt = await api.executeOptimization(["purge_standby_ram", "apply_power_profile"], true);
        setStageOutput(`Approved optimization executed: Health Δ ${opt.health_delta >= 0 ? "+" : ""}${opt.health_delta} pts.`);
      } else if (stageIdx === 8) {
        const b = await api.runBenchmark();
        setStageOutput(`Measured CPU matrix ${b.results.cpu_matrix_op_ms} ms | Disk ${b.results.disk_measured_throughput_mbps} MB/s.`);
      } else {
        setStageOutput(`Navigated to ${current.title}.`);
      }
    } catch (e: any) {
      notify("error", "Stage Error", e.message);
    }
  };

  return (
    <div className="fixed bottom-4 left-4 right-4 lg:left-[280px] z-40">
      <div className="glass-card rounded-2xl p-4 border border-violet-500/45 shadow-2xl flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2 text-violet-300 text-xs font-mono uppercase">
            <Presentation className="w-4 h-4" /> Interview Board Presentation Mode — Stage {stageIdx + 1} / {STAGES.length}
          </div>
          <div className="text-sm font-bold text-white">{current.title}</div>
          {stageOutput && (
            <div className="text-xs text-emerald-300 flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5 shrink-0" /> {stageOutput}
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setStageIdx((i) => Math.max(0, i - 1))}
            disabled={stageIdx === 0}
            className="px-3 py-1.5 rounded-lg bg-slate-800 text-xs text-slate-200 disabled:opacity-40"
          >
            Prev
          </button>
          <button
            onClick={executeStageDemo}
            className="px-3.5 py-1.5 rounded-lg bg-gradient-to-r from-violet-600 to-cyan-600 text-white text-xs font-semibold flex items-center gap-1.5"
          >
            <Play className="w-3.5 h-3.5" /> {current.actionLabel}
          </button>
          <button
            onClick={() => {
              const next = Math.min(STAGES.length - 1, stageIdx + 1);
              setStageIdx(next);
              navigate(STAGES[next].route);
            }}
            disabled={stageIdx === STAGES.length - 1}
            className="px-3 py-1.5 rounded-lg bg-slate-800 text-xs text-slate-200 flex items-center gap-1 disabled:opacity-40"
          >
            Next <ArrowRight className="w-3 h-3" />
          </button>
          <button
            onClick={() => {
              setStageIdx(0);
              setStageOutput("");
              resetScenario();
              navigate("/");
            }}
            className="p-1.5 rounded-lg bg-slate-800 text-slate-300 hover:text-white"
            title="Reset Presentation"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={() => setPresentationOpen(false)}
            className="p-1.5 rounded-lg bg-slate-800 text-slate-300 hover:text-white"
            title="Exit Presentation Mode"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};
