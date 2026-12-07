import React, { useEffect, useState } from "react";
import { Activity, CheckCircle2, History, Play, RotateCcw, Sliders } from "lucide-react";
import { useTelemetry } from "../contexts/SystemTelemetryContext";
import { api } from "../services/api";

export const SimulationPage: React.FC = () => {
  const { scenario, scenarios, intensity, activateScenario, resetScenario, notify } = useTelemetry();
  const [selectedScenario, setSelectedScenario] = useState(scenario);
  const [simIntensity, setSimIntensity] = useState(intensity);
  const [seed, setSeed] = useState(42);
  const [diagVerification, setDiagVerification] = useState<any>(null);
  const [incidents, setIncidents] = useState<any[]>([]);
  const [severityFilter, setSeverityFilter] = useState("all");

  const loadIncidents = () => {
    api.getIncidents().then((res) => setIncidents(res.incidents || [])).catch(() => {});
  };

  useEffect(() => {
    setSelectedScenario(scenario);
    loadIncidents();
  }, [scenario]);

  const handleStart = async () => {
    await api.configureSimulation(selectedScenario, simIntensity, seed, 120);
    await activateScenario(selectedScenario, simIntensity);
    const diag = await api.runDiagnostics();
    setDiagVerification(diag);
    loadIncidents();
    notify("info", "Scenario Verified", `Predicted ${diag.primary_bottleneck} vs Expected ${scenarios[selectedScenario]?.expected_bottleneck}`);
  };

  const filteredIncidents = incidents.filter(
    (inc) => severityFilter === "all" || inc.severity === severityFilter
  );

  return (
    <div className="space-y-6">
      {/* Simulation Control Center */}
      <div className="glass-card rounded-2xl p-6 space-y-5">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-cyan-300 text-xs font-mono uppercase tracking-wider">
              <Sliders className="w-4 h-4" /> Deterministic What-If Fault Simulation Lab
            </div>
            <h1 className="text-2xl font-bold text-white mt-1">10 Controlled Fault & Threat Scenarios</h1>
            <p className="text-xs text-slate-400 mt-1">
              Generates reproducible physics-coupled telemetry without harming the host machine. Always explicitly labeled SIMULATION DATA.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handleStart}
              className="px-4 py-2.5 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-bold flex items-center gap-1.5 transition"
            >
              <Play className="w-4 h-4" /> Activate & Verify ML Diagnosis
            </button>
            <button
              onClick={() => {
                resetScenario();
                setDiagVerification(null);
                loadIncidents();
              }}
              className="px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold flex items-center gap-1.5"
            >
              <RotateCcw className="w-4 h-4" /> Reset
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-3">
          {Object.entries(scenarios).map(([key, meta]) => {
            const active = selectedScenario === key;
            return (
              <button
                key={key}
                onClick={() => setSelectedScenario(key)}
                className={`text-left p-3.5 rounded-xl border transition ${
                  active
                    ? "bg-cyan-500/15 border-cyan-400 text-white shadow-glowCyan"
                    : "bg-slate-900/60 border-slate-800 text-slate-300 hover:border-slate-700"
                }`}
              >
                <div className="text-xs font-semibold">{meta.label}</div>
                <div className="text-[10px] text-slate-400 mt-1 line-clamp-2">{meta.description}</div>
                <div className="text-[10px] font-mono text-violet-300 mt-2">
                  Target: {meta.expected_bottleneck}
                </div>
              </button>
            );
          })}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 bg-slate-950/60 p-4 rounded-xl border border-slate-800">
          <div className="flex items-center gap-3 text-xs">
            <span className="text-slate-400 w-28">Intensity:</span>
            <input
              type="range"
              min={0.4}
              max={1.8}
              step={0.1}
              value={simIntensity}
              onChange={(e) => setSimIntensity(parseFloat(e.target.value))}
              className="flex-1 accent-cyan-500"
            />
            <span className="font-mono text-cyan-300 w-10">{simIntensity.toFixed(1)}x</span>
          </div>
          <div className="flex items-center gap-3 text-xs">
            <span className="text-slate-400 w-28">Random Seed:</span>
            <input
              type="number"
              value={seed}
              onChange={(e) => setSeed(Number(e.target.value))}
              className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 font-mono text-white w-32"
            />
          </div>
        </div>

        {diagVerification && (
          <div className="rounded-xl bg-emerald-950/25 border border-emerald-500/35 p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <span>
                <strong>Expected Label:</strong>{" "}
                <span className="font-mono text-slate-200">{scenarios[selectedScenario]?.expected_bottleneck}</span>{" "}
                vs <strong>ML Predicted:</strong>{" "}
                <span className="font-mono text-cyan-300">{diagVerification.primary_bottleneck}</span> (
                {(diagVerification.confidence * 100).toFixed(1)}% confidence)
              </span>
            </div>
            <span className="font-mono text-violet-300">Model: {diagVerification.model_version}</span>
          </div>
        )}
      </div>

      {/* System Incident Timeline & Correlation Engine */}
      <div className="glass-card rounded-2xl p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-white flex items-center gap-2">
              <History className="w-4 h-4 text-violet-400" /> System Incident Timeline & Correlation Feed
            </h2>
            <p className="text-xs text-slate-400">
              Chronological event stream across telemetry spikes, security scans, diagnostics, and optimizations (temporal correlation ≠ proven causation).
            </p>
          </div>
          <div className="flex items-center gap-2">
            {(["all", "info", "warning", "critical"] as const).map((sev) => (
              <button
                key={sev}
                onClick={() => setSeverityFilter(sev)}
                className={`px-3 py-1 rounded-lg text-[11px] font-mono uppercase ${
                  severityFilter === sev ? "bg-cyan-500/20 text-cyan-300" : "bg-slate-900 text-slate-400"
                }`}
              >
                {sev}
              </button>
            ))}
          </div>
        </div>

        <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
          {filteredIncidents.length === 0 ? (
            <p className="text-xs text-slate-500">No incidents recorded yet for this filter.</p>
          ) : (
            filteredIncidents.map((inc) => (
              <div
                key={inc.id}
                className="p-3 rounded-xl bg-slate-900/75 border border-slate-800 flex items-start justify-between gap-3 text-xs"
              >
                <div className="flex items-start gap-2.5">
                  <Activity
                    className={`w-4 h-4 mt-0.5 shrink-0 ${
                      inc.severity === "critical"
                        ? "text-red-400"
                        : inc.severity === "warning"
                        ? "text-amber-400"
                        : "text-cyan-400"
                    }`}
                  />
                  <div>
                    <div className="font-semibold text-white">{inc.title}</div>
                    <div className="text-[10px] font-mono text-slate-400 mt-0.5">
                      Category: {inc.category} • Origin: {inc.data_origin}
                    </div>
                  </div>
                </div>
                <span className="font-mono text-[10px] text-slate-500 shrink-0">
                  {new Date(inc.timestamp).toLocaleTimeString()}
                </span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
