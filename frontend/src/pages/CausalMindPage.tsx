import React, { useEffect, useState } from "react";
import { CheckCircle2, GitBranch, Play, RefreshCw, ShieldCheck, Sparkles } from "lucide-react";
import { ConfirmModal } from "../components/ConfirmModal";
import { useTelemetry } from "../contexts/SystemTelemetryContext";
import { api } from "../services/api";

const NODE_POSITIONS: Record<string, { x: number; y: number }> = {
  process_load: { x: 80, y: 170 },
  cpu_percent: { x: 265, y: 70 },
  ram_percent: { x: 265, y: 175 },
  net_anomaly_score: { x: 265, y: 280 },
  swap_percent: { x: 465, y: 175 },
  cpu_temp_c: { x: 465, y: 70 },
  disk_latency_ms: { x: 655, y: 175 },
  cpu_freq_ratio: { x: 655, y: 70 },
  responsiveness_loss: { x: 840, y: 165 },
};

const EDGE_COLORS: Record<string, string> = {
  EXPERIMENTALLY_VALIDATED: "#10B981",
  CAUSAL_HYPOTHESIS: "#8B5CF6",
  TEMPORAL_DEPENDENCY: "#06B6D4",
  OBSERVED_CORRELATION: "#F59E0B",
};

export const CausalMindPage: React.FC = () => {
  const { currentFrame, notify, refreshNow } = useTelemetry();
  const [graph, setGraph] = useState<any>(null);
  const [selectedNode, setSelectedNode] = useState<string | null>(null);
  const [interventionKey, setInterventionKey] = useState("kill_ram_leaker");
  const [cfIntensity, setCfIntensity] = useState(1.0);
  const [counterfactual, setCounterfactual] = useState<any>(null);
  const [ranked, setRanked] = useState<any[]>([]);
  const [experiments, setExperiments] = useState<any[]>([]);
  const [confirmValidate, setConfirmValidate] = useState<string | null>(null);

  const loadAll = async () => {
    try {
      const [g, r, ex] = await Promise.all([
        api.getCausalGraph(),
        api.getRankedInterventions(),
        api.getCausalExperiments(),
      ]);
      setGraph(g);
      setRanked(r);
      setExperiments(ex);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadAll();
  }, [currentFrame?.scenario_name, currentFrame?.data_origin]);

  const handleRunCounterfactual = async (key = interventionKey) => {
    try {
      const res = await api.runCounterfactual(key, cfIntensity);
      setCounterfactual(res);
    } catch (e: any) {
      notify("error", "Counterfactual Error", e.message);
    }
  };

  useEffect(() => {
    handleRunCounterfactual();
  }, [interventionKey, cfIntensity]);

  const handleValidate = async () => {
    if (!confirmValidate) return;
    const key = confirmValidate;
    setConfirmValidate(null);
    try {
      const res = await api.validateIntervention(key, true);
      notify(
        "success",
        "Intervention Validated",
        `Predicted health Δ ${res.predicted.health_delta} vs Actual Δ ${res.actual.health_delta} (Error: ${res.prediction_error} pts)`
      );
      await refreshNow();
      await loadAll();
    } catch (e: any) {
      notify("error", "Validation Failed", e.message);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="glass-card rounded-2xl p-6 border-violet-500/30 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-violet-300 text-xs font-mono uppercase tracking-wider">
            <Sparkles className="w-4 h-4" /> CausalMind AI — Counterfactual Causal Digital Twin
          </div>
          <h1 className="text-2xl font-bold text-white mt-1">
            Temporal Causal Graph, Counterfactuals & Intervention Validation
          </h1>
          <p className="text-xs text-slate-400 mt-1 max-w-3xl">
            Moves beyond correlation: discovers lagged temporal dependencies, evaluates counterfactual{" "}
            <span className="font-mono text-cyan-300">P(Health | do(X = x))</span> outcomes via Monte Carlo SCMs, ranks safe interventions, and measures real post-intervention prediction error.
          </p>
        </div>
        <button
          onClick={loadAll}
          className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-white flex items-center gap-1.5 shrink-0"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Refresh Causal Twin
        </button>
      </div>

      {/* Interactive SVG Causal Digital Twin Graph */}
      <div className="glass-card rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-white flex items-center gap-2">
              <GitBranch className="w-4 h-4 text-cyan-400" /> Multivariate Temporal Causal Digital Twin
            </h2>
            <p className="text-xs text-slate-400">
              Origin: <span className="font-mono text-cyan-300">{graph?.data_origin || currentFrame?.data_origin}</span> • Top Suspect Root Cause:{" "}
              <span className="font-mono text-amber-300">{graph?.top_root_cause || "--"}</span> • Click any node to trace dependencies
            </p>
          </div>
          <div className="flex flex-wrap gap-2 text-[10px] font-mono">
            {Object.entries(EDGE_COLORS).map(([k, col]) => (
              <span key={k} className="flex items-center gap-1.5 px-2 py-1 rounded bg-slate-900/80 border border-slate-800">
                <span className="w-2.5 h-1 rounded-full" style={{ backgroundColor: col }} />
                {k.replace(/_/g, " ")}
              </span>
            ))}
          </div>
        </div>

        <div className="w-full overflow-x-auto bg-[#060A13] rounded-2xl border border-slate-800/80 p-2">
          <svg viewBox="0 0 960 340" className="w-full min-w-[760px] h-72">
            <defs>
              <marker id="arrow" markerWidth="8" markerHeight="8" refX="16" refY="3" orient="auto">
                <path d="M0,0 L0,6 L7,3 z" fill="#64748B" />
              </marker>
            </defs>

            {graph?.edges?.map((e: any, idx: number) => {
              const p1 = NODE_POSITIONS[e.source];
              const p2 = NODE_POSITIONS[e.target];
              if (!p1 || !p2) return null;
              const isHighlighted = !selectedNode || selectedNode === e.source || selectedNode === e.target;
              const color = EDGE_COLORS[e.relationship_type] || "#64748B";
              return (
                <g key={idx} opacity={isHighlighted ? 0.92 : 0.16}>
                  <line
                    x1={p1.x}
                    y1={p1.y}
                    x2={p2.x}
                    y2={p2.y}
                    stroke={color}
                    strokeWidth={1.5 + e.confidence * 2}
                    markerEnd="url(#arrow)"
                  />
                  <text
                    x={(p1.x + p2.x) / 2}
                    y={(p1.y + p2.y) / 2 - 5}
                    fill="#94A3B8"
                    fontSize="9"
                    textAnchor="middle"
                    fontFamily="JetBrains Mono"
                  >
                    {e.confidence.toFixed(2)} (L{e.lag_steps})
                  </text>
                </g>
              );
            })}

            {graph?.nodes?.map((n: any) => {
              const pos = NODE_POSITIONS[n.id];
              if (!pos) return null;
              const isSel = selectedNode === n.id;
              const fill = n.elevated ? "rgba(239,68,68,0.22)" : "rgba(15,23,42,0.95)";
              const stroke = isSel ? "#06B6D4" : n.elevated ? "#EF4444" : "#334155";
              return (
                <g
                  key={n.id}
                  onClick={() => setSelectedNode(isSel ? null : n.id)}
                  className="cursor-pointer"
                >
                  <rect
                    x={pos.x - 68}
                    y={pos.y - 26}
                    width={136}
                    height={52}
                    rx={12}
                    fill={fill}
                    stroke={stroke}
                    strokeWidth={isSel ? 2.4 : 1.4}
                  />
                  <text x={pos.x} y={pos.y - 5} fill="#F1F5F9" fontSize="10.5" fontWeight="600" textAnchor="middle">
                    {n.label}
                  </text>
                  <text
                    x={pos.x}
                    y={pos.y + 13}
                    fill={n.elevated ? "#FCA5A5" : "#38BDF8"}
                    fontSize="11"
                    fontWeight="700"
                    textAnchor="middle"
                    fontFamily="JetBrains Mono"
                  >
                    {n.current_value}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
        <p className="text-[11px] text-slate-500">{graph?.methodology_note}</p>
      </div>

      {/* Counterfactual Engine + Multi-Objective Safe Optimizer */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-6 glass-card rounded-2xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Counterfactual Simulation Engine (do-operator)</h2>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-violet-500/20 text-violet-300">
              {counterfactual?.status_label || "SCM MONTE CARLO"}
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <select
              value={interventionKey}
              onChange={(e) => setInterventionKey(e.target.value)}
              className="bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
            >
              <option value="kill_ram_leaker">What if: Close Top RAM Leaker?</option>
              <option value="throttle_background">What if: Lower Background CPU Priority?</option>
              <option value="flush_disk_queue">What if: Flush Disk I/O Queue?</option>
              <option value="apply_power_profile">What if: Apply Thermal Power-Cap?</option>
              <option value="isolate_suspicious">What if: Isolate Suspicious Process?</option>
            </select>
            <div className="flex items-center gap-2 bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs">
              <span className="text-slate-400">Strength:</span>
              <input
                type="range"
                min={0.3}
                max={1.5}
                step={0.1}
                value={cfIntensity}
                onChange={(e) => setCfIntensity(parseFloat(e.target.value))}
                className="flex-1 accent-violet-500"
              />
              <span className="font-mono text-cyan-300">{cfIntensity.toFixed(1)}x</span>
            </div>
          </div>

          {counterfactual && (
            <div className="space-y-3">
              <div className="text-xs font-mono text-cyan-300 bg-slate-950/70 p-3 rounded-xl border border-slate-800">
                {counterfactual.query}
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                {[
                  { label: "CPU Δ", data: counterfactual.counterfactual_outcomes.cpu_percent, unit: "%" },
                  { label: "RAM Δ", data: counterfactual.counterfactual_outcomes.ram_percent, unit: "%" },
                  { label: "Latency Δ", data: counterfactual.counterfactual_outcomes.disk_latency_ms, unit: "ms" },
                  { label: "Temp Δ", data: counterfactual.counterfactual_outcomes.cpu_temp_c, unit: "°C" },
                ].map((o) => (
                  <div key={o.label} className="bg-slate-900/80 border border-slate-800 rounded-xl p-3">
                    <div className="text-[10px] text-slate-400 uppercase">{o.label}</div>
                    <div className="mono-num text-sm font-bold text-emerald-300 mt-1">
                      {o.data.expected_delta}{o.unit}
                    </div>
                    <div className="text-[10px] font-mono text-slate-500">
                      90% CI [{o.data.ci_low}, {o.data.ci_high}]
                    </div>
                  </div>
                ))}
              </div>
              <div className="flex items-center justify-between bg-emerald-950/25 border border-emerald-500/30 rounded-xl p-3 text-xs">
                <span>
                  Projected Health:{" "}
                  <strong className="mono-num text-emerald-300">
                    {counterfactual.baseline.health_score} → {counterfactual.counterfactual_outcomes.projected_health_score}/100
                  </strong>
                </span>
                <span className="text-slate-400 text-[11px]">{counterfactual.reversibility}</span>
              </div>
              <p className="text-[11px] text-amber-300/90">Side-effect note: {counterfactual.side_effect_note}</p>
            </div>
          )}
        </div>

        {/* Multi-Objective Safe Optimizer */}
        <div className="lg:col-span-6 glass-card rounded-2xl p-5 space-y-4">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-emerald-400" /> Constrained Multi-Objective Safe Optimizer
          </h2>
          <div className="space-y-2.5">
            {ranked.map((item, idx) => (
              <div
                key={item.intervention_key}
                className="p-3.5 rounded-xl bg-slate-900/75 border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-cyan-500/15 text-cyan-300">
                      #{idx + 1} Utility {item.utility_score}
                    </span>
                    <span className="text-xs font-semibold text-white">{item.title}</span>
                  </div>
                  <div className="text-[11px] font-mono text-slate-400">
                    Est. Health +{item.expected_health_delta} pts • Risk: {item.risk_level} • Stability: {item.stability_score}
                  </div>
                </div>
                <button
                  onClick={() => setConfirmValidate(item.intervention_key)}
                  className="shrink-0 px-3 py-1.5 rounded-lg bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold flex items-center gap-1 transition"
                >
                  <Play className="w-3.5 h-3.5" /> Validate & Run
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Intervention Validation Lab Log */}
      <div className="glass-card rounded-2xl p-5 space-y-3">
        <h2 className="text-sm font-semibold text-white flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-400" /> Intervention Validation Lab (Predicted vs. Actual Error)
        </h2>
        {experiments.length === 0 ? (
          <p className="text-xs text-slate-400">
            Click "Validate & Run" on any ranked intervention above to execute a controlled intervention and measure counterfactual prediction error.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 font-mono">
                  <th className="py-2 pr-4">Exp ID</th>
                  <th className="py-2 pr-4">Origin</th>
                  <th className="py-2 pr-4">Scenario</th>
                  <th className="py-2 pr-4">Intervention</th>
                  <th className="py-2 pr-4">Predicted Health Δ</th>
                  <th className="py-2 pr-4">Actual Health Δ</th>
                  <th className="py-2">Abs Prediction Error</th>
                </tr>
              </thead>
              <tbody>
                {experiments.map((ex) => (
                  <tr key={ex.id} className="border-b border-slate-800/60">
                    <td className="py-2.5 pr-4 font-mono text-slate-300">#{ex.id}</td>
                    <td className="py-2.5 pr-4 font-mono text-cyan-300">{ex.data_origin}</td>
                    <td className="py-2.5 pr-4 text-slate-300">{ex.scenario_name}</td>
                    <td className="py-2.5 pr-4 font-semibold text-white">{ex.intervention_name}</td>
                    <td className="py-2.5 pr-4 font-mono text-violet-300">{ex.predicted_deltas?.health_delta}</td>
                    <td className="py-2.5 pr-4 font-mono text-emerald-300">{ex.actual_deltas?.health_delta}</td>
                    <td className="py-2.5 font-mono text-amber-300">{ex.prediction_error} pts</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <ConfirmModal
        open={confirmValidate !== null}
        title="Approve Intervention Validation Experiment"
        description="Executes the selected reversible intervention, collects post-intervention telemetry, and computes counterfactual prediction error."
        details={confirmValidate ? [`Intervention: ${confirmValidate}`] : []}
        confirmLabel="Approve & Validate"
        onConfirm={handleValidate}
        onCancel={() => setConfirmValidate(null)}
      />
    </div>
  );
};
