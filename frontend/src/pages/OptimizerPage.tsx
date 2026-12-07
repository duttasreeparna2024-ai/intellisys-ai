import React, { useEffect, useState } from "react";
import { CheckSquare, Download, Gauge, Play, Square, Zap } from "lucide-react";
import { ConfirmModal } from "../components/ConfirmModal";
import { useTelemetry } from "../contexts/SystemTelemetryContext";
import { api } from "../services/api";

export const OptimizerPage: React.FC = () => {
  const { notify, refreshNow } = useTelemetry();
  const [audit, setAudit] = useState<any>(null);
  const [selectedKeys, setSelectedKeys] = useState<string[]>([]);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [optResult, setOptResult] = useState<any>(null);
  const [benchmark, setBenchmark] = useState<any>(null);
  const [benchLoading, setBenchLoading] = useState(false);

  const loadAudit = async () => {
    try {
      const res = await api.auditOptimization();
      setAudit(res);
      setSelectedKeys(res.categories.map((c: any) => c.action_key));
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadAudit();
  }, []);

  const toggleKey = (key: string) => {
    setSelectedKeys((prev) => (prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]));
  };

  const handleExecute = async () => {
    setConfirmOpen(false);
    try {
      const res = await api.executeOptimization(selectedKeys, true);
      setOptResult(res);
      await refreshNow();
      notify("success", "Optimization Complete", `Health Score changed by ${res.health_delta >= 0 ? "+" : ""}${res.health_delta} pts`);
    } catch (e: any) {
      notify("error", "Optimization Failed", e.message);
    }
  };

  const handleRunBenchmark = async () => {
    setBenchLoading(true);
    try {
      const res = await api.runBenchmark();
      setBenchmark(res);
      notify("info", "Bounded Benchmark Complete", `Disk throughput: ${res.results.disk_measured_throughput_mbps} MB/s`);
    } catch (e: any) {
      notify("error", "Benchmark Error", e.message);
    } finally {
      setBenchLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Hero */}
      <div className="glass-card rounded-2xl p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-emerald-500/20">
        <div>
          <div className="flex items-center gap-2 text-emerald-300 text-xs font-mono uppercase tracking-wider">
            <Zap className="w-4 h-4" /> AI System Doctor & Safe Performance Accelerator
          </div>
          <h1 className="text-2xl font-bold text-white mt-1">Analyze, Approve & Verify Optimization</h1>
          <p className="text-xs text-slate-400 mt-1">
            All optimizations require explicit user approval, protect OS-critical files, and record measured before/after telemetry.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            onClick={() => setConfirmOpen(true)}
            disabled={selectedKeys.length === 0}
            className="px-5 py-3 rounded-xl bg-gradient-to-r from-emerald-600 to-cyan-600 hover:from-emerald-500 hover:to-cyan-500 text-white text-xs font-bold flex items-center gap-2 transition disabled:opacity-50"
          >
            <Zap className="w-4 h-4" /> ANALYZE & OPTIMIZE MY COMPUTER
          </button>
          <a
            href="/api/reports/optimization?format=pdf"
            className="px-3.5 py-3 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-200 flex items-center gap-1.5"
          >
            <Download className="w-4 h-4" /> PDF
          </a>
        </div>
      </div>

      {/* Audit Checklist */}
      {audit && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <div className="lg:col-span-8 glass-card rounded-2xl p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-white">Reclaimable Resource & Tuning Audit</h2>
              <span className="text-[11px] font-mono text-cyan-300">{audit.data_origin} AUDIT</span>
            </div>
            <div className="space-y-2.5">
              {audit.categories.map((c: any) => {
                const checked = selectedKeys.includes(c.action_key);
                return (
                  <div
                    key={c.action_key}
                    onClick={() => toggleKey(c.action_key)}
                    className={`p-4 rounded-xl border cursor-pointer flex items-start justify-between gap-3 transition ${
                      checked ? "bg-emerald-500/10 border-emerald-500/35" : "bg-slate-900/60 border-slate-800"
                    }`}
                  >
                    <div className="flex items-start gap-3">
                      {checked ? (
                        <CheckSquare className="w-4 h-4 text-emerald-400 mt-0.5 shrink-0" />
                      ) : (
                        <Square className="w-4 h-4 text-slate-500 mt-0.5 shrink-0" />
                      )}
                      <div>
                        <div className="text-xs font-semibold text-white">{c.title}</div>
                        <div className="text-[11px] text-slate-400 mt-0.5">{c.description}</div>
                      </div>
                    </div>
                    <div className="text-right shrink-0">
                      <div className="text-xs font-mono text-cyan-300">{c.estimated_gain}</div>
                      <div className="text-[10px] font-mono text-slate-400 mt-0.5">
                        Risk: {c.risk_level} • {c.reversible ? "Reversible" : "Cleanup"}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="lg:col-span-4 glass-card rounded-2xl p-5 space-y-3">
            <h2 className="text-sm font-semibold text-white">Startup Application Audit</h2>
            <p className="text-xs text-slate-400">Non-OS user startup launchers audited for boot latency impact.</p>
            <div className="space-y-2">
              {audit.startup_apps.map((app: any) => (
                <div key={app.name} className="p-3 rounded-xl bg-slate-900/75 border border-slate-800 flex items-center justify-between text-xs">
                  <div>
                    <div className="font-semibold text-slate-200">{app.name}</div>
                    <div className="text-[10px] text-slate-500">{app.publisher}</div>
                  </div>
                  <span
                    className={`text-[10px] font-mono px-2 py-0.5 rounded ${
                      app.impact === "High" ? "bg-amber-500/20 text-amber-300" : "bg-slate-800 text-slate-300"
                    }`}
                  >
                    {app.impact} Impact
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Before vs After Impact Report */}
      {optResult && (
        <div className="glass-card rounded-2xl p-6 border-emerald-500/35 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-white">Measured Before vs. After Optimization Impact</h2>
            <span className="font-mono text-sm font-bold text-emerald-400">
              Health Delta: {optResult.health_delta >= 0 ? "+" : ""}{optResult.health_delta} pts
            </span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            {[
              { label: "Health Score", b: optResult.before_metrics.health_score, a: optResult.after_metrics.health_score, unit: "/100" },
              { label: "CPU Load", b: optResult.before_metrics.cpu_percent, a: optResult.after_metrics.cpu_percent, unit: "%" },
              { label: "RAM Used", b: optResult.before_metrics.ram_percent, a: optResult.after_metrics.ram_percent, unit: "%" },
              { label: "RAM Free", b: optResult.before_metrics.ram_available_gb, a: optResult.after_metrics.ram_available_gb, unit: " GB" },
              { label: "Disk Latency", b: optResult.before_metrics.disk_latency_ms ?? "N/A", a: optResult.after_metrics.disk_latency_ms ?? "N/A", unit: " ms" },
              { label: "CPU Temp", b: optResult.before_metrics.cpu_temp_c ?? "N/A", a: optResult.after_metrics.cpu_temp_c ?? "N/A", unit: "°C" },
            ].map((m) => (
              <div key={m.label} className="bg-slate-900/80 border border-slate-800 rounded-xl p-3">
                <div className="text-[10px] text-slate-400 uppercase">{m.label}</div>
                <div className="font-mono text-xs text-slate-400 mt-1">
                  {m.b}{m.unit} → <span className="text-emerald-300 font-bold">{m.a}{m.unit}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Performance Benchmark Arena */}
      <div className="glass-card rounded-2xl p-6 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-white flex items-center gap-2">
              <Gauge className="w-4 h-4 text-cyan-400" /> Controlled Performance Benchmark Arena
            </h2>
            <p className="text-xs text-slate-400">
              Runs a safe, bounded (&lt;1.5s) CPU matrix, 8MB memory copy, and 2MB fsync disk benchmark to verify responsiveness.
            </p>
          </div>
          <button
            onClick={handleRunBenchmark}
            disabled={benchLoading}
            className="px-4 py-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold flex items-center gap-1.5 transition"
          >
            <Play className="w-3.5 h-3.5" /> {benchLoading ? "Benchmarking..." : "Run Bounded Benchmark"}
          </button>
        </div>

        {benchmark && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4">
              <div className="text-[10px] text-slate-400 uppercase">CPU Matrix (280×280)</div>
              <div className="mono-num text-xl font-bold text-cyan-300 mt-1">{benchmark.results.cpu_matrix_op_ms} ms</div>
            </div>
            <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4">
              <div className="text-[10px] text-slate-400 uppercase">Memory 8MB Alloc/Copy</div>
              <div className="mono-num text-xl font-bold text-violet-300 mt-1">{benchmark.results.memory_8mb_alloc_ms} ms</div>
            </div>
            <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4">
              <div className="text-[10px] text-slate-400 uppercase">Disk 2MB Fsync R/W</div>
              <div className="mono-num text-xl font-bold text-amber-300 mt-1">{benchmark.results.disk_2mb_fsync_rw_ms} ms</div>
            </div>
            <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4">
              <div className="text-[10px] text-slate-400 uppercase">Disk Throughput</div>
              <div className="mono-num text-xl font-bold text-emerald-300 mt-1">{benchmark.results.disk_measured_throughput_mbps} MB/s</div>
            </div>
          </div>
        )}
      </div>

      <ConfirmModal
        open={confirmOpen}
        title="Approve System Optimization Plan"
        description={`You are approving ${selectedKeys.length} safe, non-destructive optimization action(s). Every action is logged to the audit trail.`}
        details={selectedKeys.map((k) => `Action key: ${k}`)}
        confirmLabel="Approve & Execute"
        onConfirm={handleExecute}
        onCancel={() => setConfirmOpen(false)}
      />
    </div>
  );
};
