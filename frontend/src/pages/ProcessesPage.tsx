import React, { useMemo, useState } from "react";
import { ArrowDownWideNarrow, Cpu, Lock, Search, ShieldAlert, X } from "lucide-react";
import { ConfirmModal } from "../components/ConfirmModal";
import { useTelemetry } from "../contexts/SystemTelemetryContext";
import { api } from "../services/api";
import { ProcessItem } from "../types/telemetry";

export const ProcessesPage: React.FC = () => {
  const { currentFrame, notify, refreshNow } = useTelemetry();
  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState<"cpu_percent" | "memory_mb" | "anomaly_score">("cpu_percent");
  const [selected, setSelected] = useState<ProcessItem | null>(null);
  const [confirmAction, setConfirmAction] = useState<{
    open: boolean;
    action: "lower_priority" | "terminate";
    proc: ProcessItem | null;
  }>({ open: false, action: "lower_priority", proc: null });

  const processes = useMemo(() => {
    const raw = currentFrame?.processes || [];
    const filtered = raw.filter(
      (p) =>
        p.name.toLowerCase().includes(search.toLowerCase()) ||
        String(p.pid).includes(search) ||
        (p.exe_path || "").toLowerCase().includes(search.toLowerCase())
    );
    return [...filtered].sort((a, b) => (b[sortBy] || 0) - (a[sortBy] || 0));
  }, [currentFrame?.processes, search, sortBy]);

  const handleAction = async () => {
    if (!confirmAction.proc) return;
    const { proc, action } = confirmAction;
    setConfirmAction({ open: false, action: "lower_priority", proc: null });
    try {
      const res = await api.processAction(proc.pid, action, true);
      notify("success", "Process Action Executed", res.message);
      setSelected(null);
      await refreshNow();
    } catch (e: any) {
      notify("error", "Action Blocked", e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="glass-card rounded-2xl p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-cyan-300 text-xs font-mono uppercase tracking-wider">
            <Cpu className="w-4 h-4" /> Live Process & Hardware Inspector
          </div>
          <h1 className="text-xl font-bold text-white mt-1">
            Task-Manager Process Telemetry ({processes.length} visible)
          </h1>
          <p className="text-xs text-slate-400">
            Origin: {currentFrame?.data_origin || "SIMULATION"} • Protected OS kernel/system processes are shielded from termination.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search PID, name, path..."
              className="bg-slate-900 border border-slate-700 rounded-xl pl-9 pr-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
            />
          </div>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as any)}
            className="bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-200"
          >
            <option value="cpu_percent">Sort: CPU %</option>
            <option value="memory_mb">Sort: Memory (MB)</option>
            <option value="anomaly_score">Sort: AI Anomaly Score</option>
          </select>
        </div>
      </div>

      <div className="glass-card rounded-2xl p-5 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-800 text-slate-400 font-mono">
              <th className="py-2.5 pr-4">PID / PPID</th>
              <th className="py-2.5 pr-4">Process Name</th>
              <th className="py-2.5 pr-4">Signature</th>
              <th className="py-2.5 pr-4">CPU %</th>
              <th className="py-2.5 pr-4">Memory</th>
              <th className="py-2.5 pr-4">AI Anomaly</th>
              <th className="py-2.5 pr-4">Risk</th>
              <th className="py-2.5">Inspect</th>
            </tr>
          </thead>
          <tbody>
            {processes.map((p) => (
              <tr
                key={p.pid}
                onClick={() => setSelected(p)}
                className="border-b border-slate-800/60 hover:bg-slate-900/60 cursor-pointer transition"
              >
                <td className="py-3 pr-4 font-mono text-slate-300">
                  {p.pid} <span className="text-slate-500">/ {p.ppid ?? 0}</span>
                </td>
                <td className="py-3 pr-4">
                  <div className="flex items-center gap-2 font-semibold text-white">
                    {p.protected && (
                      <span title="Protected OS Process">
                        <Lock className="w-3.5 h-3.5 text-cyan-400" />
                      </span>
                    )}
                    <span>{p.name}</span>
                  </div>
                  <div className="text-[10px] font-mono text-slate-500 truncate max-w-[260px]">{p.exe_path}</div>
                </td>
                <td className="py-3 pr-4 font-mono text-[11px] text-slate-300">{p.signature_status}</td>
                <td className="py-3 pr-4 font-mono text-cyan-300 font-semibold">{p.cpu_percent}%</td>
                <td className="py-3 pr-4 font-mono text-violet-300">
                  {p.memory_mb} MB <span className="text-slate-500">({p.memory_percent}%)</span>
                </td>
                <td className="py-3 pr-4 font-mono">{p.anomaly_score}</td>
                <td className="py-3 pr-4">
                  <span
                    className={`text-[10px] font-mono px-2 py-0.5 rounded border ${
                      p.risk_level === "HIGH RISK"
                        ? "bg-red-500/20 text-red-300 border-red-500/40"
                        : p.risk_level === "SUSPICIOUS"
                        ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
                        : "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                    }`}
                  >
                    {p.risk_level}
                  </span>
                </td>
                <td className="py-3">
                  <button className="text-cyan-400 hover:underline font-medium">Details</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Process Detail Drawer */}
      {selected && (
        <div className="fixed inset-y-0 right-0 z-40 w-full max-w-md bg-[#090F1E]/98 border-l border-cyan-500/25 backdrop-blur-xl p-6 flex flex-col justify-between shadow-2xl">
          <div className="space-y-4 overflow-y-auto">
            <div className="flex items-start justify-between">
              <div>
                <h2 className="text-lg font-bold text-white">{selected.name}</h2>
                <p className="text-xs font-mono text-cyan-300">
                  PID {selected.pid} • Parent PID {selected.ppid ?? 0}
                </p>
              </div>
              <button onClick={() => setSelected(null)} className="text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-3.5 text-xs font-mono space-y-1.5">
              <div><span className="text-slate-400">Path:</span> <span className="text-slate-200 break-all">{selected.exe_path}</span></div>
              <div><span className="text-slate-400">Signature:</span> <span className="text-slate-200">{selected.signature_status}</span></div>
              <div><span className="text-slate-400">CPU / RAM:</span> <span className="text-cyan-300">{selected.cpu_percent}% / {selected.memory_mb} MB</span></div>
              <div><span className="text-slate-400">Disk / Net:</span> <span className="text-slate-200">{selected.disk_io_mbps ?? "N/A"} MB/s | {selected.net_kbps ?? "N/A"} KB/s</span></div>
            </div>

            <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-4 space-y-2">
              <div className="flex items-center gap-2 text-xs font-semibold text-white">
                <ShieldAlert className="w-4 h-4 text-amber-400" /> AI Risk Explanation
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">
                {selected.suspicious_reason ||
                  "Process behavior falls within expected OS baseline. Note: high CPU usage alone is never treated as proof of malicious activity."}
              </p>
            </div>
          </div>

          <div className="pt-4 border-t border-slate-800 space-y-2.5">
            {selected.protected ? (
              <div className="text-xs text-cyan-300 bg-cyan-500/10 border border-cyan-500/30 rounded-xl p-3 flex items-center gap-2">
                <Lock className="w-4 h-4 shrink-0" />
                Protected OS process: priority & termination controls are locked for system stability.
              </div>
            ) : (
              <div className="flex gap-2.5">
                <button
                  onClick={() => setConfirmAction({ open: true, action: "lower_priority", proc: selected })}
                  className="flex-1 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-white flex items-center justify-center gap-1.5"
                >
                  <ArrowDownWideNarrow className="w-4 h-4" /> Lower Priority
                </button>
                <button
                  onClick={() => setConfirmAction({ open: true, action: "terminate", proc: selected })}
                  className="flex-1 py-2.5 rounded-xl bg-red-600 hover:bg-red-500 text-xs font-semibold text-white"
                >
                  Terminate Process
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      <ConfirmModal
        open={confirmAction.open}
        danger={confirmAction.action === "terminate"}
        title={confirmAction.action === "terminate" ? "Confirm Process Termination" : "Lower Process Scheduling Priority"}
        description={
          confirmAction.action === "terminate"
            ? "Terminating a running process may lose unsaved work in that application. Please confirm identity and PID."
            : "Lowers OS scheduling priority so foreground interactive applications stay responsive."
        }
        details={
          confirmAction.proc
            ? [
                `Process: ${confirmAction.proc.name} (PID ${confirmAction.proc.pid})`,
                `Path: ${confirmAction.proc.exe_path || "N/A"}`,
                `Risk: ${confirmAction.proc.risk_level} (Anomaly ${confirmAction.proc.anomaly_score})`,
              ]
            : []
        }
        confirmLabel={confirmAction.action === "terminate" ? "Terminate Process" : "Apply Priority Change"}
        onConfirm={handleAction}
        onCancel={() => setConfirmAction({ open: false, action: "lower_priority", proc: null })}
      />
    </div>
  );
};
