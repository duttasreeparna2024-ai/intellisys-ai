import React, { useEffect, useState } from "react";
import {
  CheckCircle2,
  FileSearch,
  FolderSearch,
  Lock,
  RotateCcw,
  ShieldAlert,
  Trash2,
  Upload,
} from "lucide-react";
import { ConfirmModal } from "../components/ConfirmModal";
import { useTelemetry } from "../contexts/SystemTelemetryContext";
import { api } from "../services/api";

export const SecurityPage: React.FC = () => {
  const { notify, refreshNow } = useTelemetry();
  const [scanMode, setScanMode] = useState<"quick" | "directory" | "deep">("quick");
  const [dirPath, setDirPath] = useState("");
  const [scanning, setScanning] = useState(false);
  const [scanResult, setScanResult] = useState<any>(null);
  const [findings, setFindings] = useState<any[]>([]);
  const [quarantine, setQuarantine] = useState<any[]>([]);
  const [uploadAnalysis, setUploadAnalysis] = useState<any>(null);
  const [activeTab, setActiveTab] = useState<"findings" | "vault">("findings");
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [confirmState, setConfirmState] = useState<{
    open: boolean;
    type: "quarantine" | "restore" | "purge";
    item: any;
  }>({ open: false, type: "quarantine", item: null });

  const reloadTables = async () => {
    try {
      const [f, q] = await Promise.all([api.getSecurityFindings(), api.getQuarantine()]);
      setFindings(f);
      setQuarantine(q);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    reloadTables();
  }, []);

  const handleRunScan = async () => {
    setScanning(true);
    try {
      const res = await api.runSecurityScan(scanMode, scanMode === "directory" ? dirPath : undefined);
      setScanResult(res);
      await reloadTables();
      notify("info", "Security Scan Complete", `Scanned ${res.items_scanned} items • ${res.findings_count} finding(s)`);
    } catch (e: any) {
      notify("error", "Scan Failed", e.message);
    } finally {
      setScanning(false);
    }
  };

  const handleFileUpload = async (file: File | undefined) => {
    if (!file) return;
    try {
      const res = await api.uploadAnalyzeFile(file);
      setUploadAnalysis(res);
      notify("info", "Static File Analysis Complete", `${res.filename}: ${res.classification}`);
    } catch (e: any) {
      notify("error", "Upload Analysis Failed", e.message);
    }
  };

  const handleConfirmAction = async () => {
    const { type, item } = confirmState;
    setConfirmState({ open: false, type: "quarantine", item: null });
    try {
      if (type === "quarantine") {
        await api.quarantineItem({
          finding_id: item.id,
          target_name: item.target_name,
          target_path: item.target_path || "Unknown",
          sha256: item.sha256,
          evidence: item.evidence || [],
          confirmed: true,
        });
        notify("success", "Item Quarantined", `${item.target_name} isolated safely.`);
      } else if (type === "restore") {
        await api.restoreQuarantine(item.id);
        notify("success", "Item Restored", `${item.item_name} verified via SHA-256 and restored.`);
      } else if (type === "purge") {
        await api.purgeQuarantine(item.id);
        notify("warning", "Item Purged", `${item.item_name} permanently removed from vault.`);
      }
      await reloadTables();
      await refreshNow();
    } catch (e: any) {
      notify("error", "Operation Failed", e.message);
    }
  };

  return (
    <div className="space-y-6">
      {/* Control Header */}
      <div className="glass-card rounded-2xl p-6 space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-red-400 text-xs font-mono uppercase tracking-wider">
              <ShieldAlert className="w-4 h-4" /> AI Malware, Entropy & Behavioral Security Scanner
            </div>
            <h1 className="text-2xl font-bold text-white mt-1">Static File & Process Security Audit</h1>
            <p className="text-xs text-slate-400 mt-1">
              Combines SHA-256 hashing, Shannon entropy, PE section analysis, byte signatures, and XGBoost static classification. Never executes uploaded files.
            </p>
          </div>
          <button
            onClick={handleRunScan}
            disabled={scanning}
            className="px-5 py-3 rounded-xl bg-gradient-to-r from-red-600 to-rose-600 hover:from-red-500 hover:to-rose-500 text-white text-xs font-bold flex items-center gap-2 shadow-glowRed transition disabled:opacity-60"
          >
            <FolderSearch className="w-4 h-4" />
            {scanning ? "Scanning Authorized Scope..." : "Start Security Audit"}
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {[
            { id: "quick", title: "Quick Process & Memory Audit", desc: "Inspects running processes, execution paths, and behavioural anomaly scores." },
            { id: "directory", title: "Selected Directory Static Scan", desc: "Computes SHA-256, Shannon entropy, and PE headers for files in an authorized folder." },
            { id: "deep", title: "Deep Authorized System Audit", desc: "Expanded multi-directory & runtime audit with explicit skipped/permission reporting." },
          ].map((m) => (
            <button
              key={m.id}
              onClick={() => setScanMode(m.id as any)}
              className={`text-left p-4 rounded-xl border transition ${
                scanMode === m.id
                  ? "bg-cyan-500/15 border-cyan-400 text-white"
                  : "bg-slate-900/60 border-slate-800 text-slate-300 hover:border-slate-700"
              }`}
            >
              <div className="text-xs font-semibold">{m.title}</div>
              <div className="text-[11px] text-slate-400 mt-1">{m.desc}</div>
            </button>
          ))}
        </div>

        {scanMode === "directory" && (
          <input
            value={dirPath}
            onChange={(e) => setDirPath(e.target.value)}
            placeholder="Optional local directory path (defaults to project local-agent/ folder)"
            className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3.5 py-2.5 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-400"
          />
        )}

        {scanResult && (
          <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-4 text-xs space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2 font-mono">
              <span className="text-cyan-300">
                Origin: {scanResult.data_origin} | Mode: {scanResult.scan_mode.toUpperCase()}
              </span>
              <span className="text-slate-300">
                Scanned: {scanResult.items_scanned} | Permission Denied: {scanResult.permission_denied_count} | Duration: {scanResult.duration_seconds}s
              </span>
            </div>
            <div className="text-[11px] text-slate-400">
              <strong>Honest Scope Disclosure:</strong> {scanResult.scope_report?.honesty_note} Skipped:{" "}
              {scanResult.scope_report?.skipped_locations?.join("; ")}
            </div>
          </div>
        )}
      </div>

      {/* Secure Static Upload Analyzer */}
      <div className="glass-card rounded-2xl p-6 grid grid-cols-1 lg:grid-cols-12 gap-5 items-center">
        <div className="lg:col-span-5">
          <label className="flex flex-col items-center justify-center border-2 border-dashed border-cyan-500/35 hover:border-cyan-400 rounded-2xl p-6 cursor-pointer bg-slate-950/50 transition text-center">
            <Upload className="w-8 h-8 text-cyan-400 mb-2" />
            <span className="text-sm font-semibold text-white">Upload File for Static + ML Inspection</span>
            <span className="text-[11px] text-slate-400 mt-1">Max 10 MB • SHA-256 + Shannon Entropy + PE Header • Never Executed</span>
            <input type="file" className="hidden" onChange={(e) => handleFileUpload(e.target.files?.[0])} />
          </label>
        </div>

        <div className="lg:col-span-7">
          {uploadAnalysis ? (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <FileSearch className="w-4 h-4 text-cyan-300" />
                  <span className="font-mono text-sm font-bold text-white">{uploadAnalysis.filename}</span>
                </div>
                <span
                  className={`text-[11px] font-mono px-2.5 py-1 rounded border ${
                    uploadAnalysis.classification === "LOW RISK"
                      ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/40"
                      : "bg-red-500/20 text-red-300 border-red-500/40"
                  }`}
                >
                  {uploadAnalysis.classification} ({uploadAnalysis.risk_score}/100)
                </span>
              </div>
              <div className="grid grid-cols-3 gap-2.5 text-xs font-mono">
                <div className="bg-slate-900/80 p-2.5 rounded-xl border border-slate-800">
                  <div className="text-[10px] text-slate-400">SHANNON ENTROPY</div>
                  <div className="text-sm font-bold text-amber-300 mt-0.5">{uploadAnalysis.shannon_entropy} / 8.0</div>
                </div>
                <div className="bg-slate-900/80 p-2.5 rounded-xl border border-slate-800">
                  <div className="text-[10px] text-slate-400">ML STATIC PROB</div>
                  <div className="text-sm font-bold text-violet-300 mt-0.5">{(uploadAnalysis.ml_malicious_probability * 100).toFixed(1)}%</div>
                </div>
                <div className="bg-slate-900/80 p-2.5 rounded-xl border border-slate-800">
                  <div className="text-[10px] text-slate-400">PE EXECUTABLE</div>
                  <div className="text-sm font-bold text-cyan-300 mt-0.5">{uploadAnalysis.is_pe ? "YES (MZ)" : "NO"}</div>
                </div>
              </div>
              <div className="text-[11px] font-mono text-slate-400 break-all bg-slate-950/60 p-2.5 rounded-xl border border-slate-800">
                SHA-256: {uploadAnalysis.sha256}
              </div>
            </div>
          ) : (
            <div className="text-xs text-slate-400 space-y-1.5">
              <p className="text-slate-200 font-semibold">Zero-Execution Static Sandbox Ready</p>
              <p>
                Drop any executable, script, or EICAR test file to inspect cryptographic hash, Shannon entropy{" "}
                <span className="font-mono text-cyan-300">H(X) = -Σ p(x) log₂ p(x)</span>, Windows PE section entropy, and static XGBoost classification.
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Findings vs Quarantine Vault Tabs */}
      <div className="glass-card rounded-2xl p-5 space-y-4">
        <div className="flex items-center gap-2 border-b border-slate-800 pb-3">
          <button
            onClick={() => setActiveTab("findings")}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold transition ${
              activeTab === "findings" ? "bg-cyan-500/20 text-cyan-300" : "text-slate-400 hover:text-white"
            }`}
          >
            Detection Findings ({findings.length})
          </button>
          <button
            onClick={() => setActiveTab("vault")}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold transition flex items-center gap-1.5 ${
              activeTab === "vault" ? "bg-amber-500/20 text-amber-300" : "text-slate-400 hover:text-white"
            }`}
          >
            <Lock className="w-3.5 h-3.5" /> Reversible Quarantine Vault ({quarantine.length})
          </button>
        </div>

        {activeTab === "findings" ? (
          findings.length === 0 ? (
            <div className="text-xs text-slate-400 py-4 flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" /> No active security findings. Inject a cryptominer/ransomware scenario or scan an authorized directory to test detection.
            </div>
          ) : (
            <div className="space-y-3">
              {findings.map((f) => (
                <div key={f.id} className="rounded-xl bg-slate-900/75 border border-slate-800 p-4 space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <span className="font-mono text-sm font-bold text-white">{f.target_name}</span>
                      <span className="ml-2 text-[11px] font-mono text-slate-400">
                        {f.pid ? `PID ${f.pid}` : ""} • Entropy {f.shannon_entropy ?? "N/A"}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-red-500/20 text-red-300 border border-red-500/40">
                        {f.classification} ({f.risk_score})
                      </span>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                        {f.status}
                      </span>
                    </div>
                  </div>
                  <div className="text-[11px] font-mono text-slate-400 truncate">{f.target_path}</div>

                  {expandedId === f.id && (
                    <div className="bg-slate-950/70 rounded-lg p-3 border border-slate-800 text-xs text-slate-300 space-y-1">
                      <p><strong>AI Explanation:</strong> {f.explanation}</p>
                      <ul className="font-mono text-[11px] text-slate-400">
                        {f.evidence?.map((e: string, i: number) => <li key={i}>• {e}</li>)}
                      </ul>
                    </div>
                  )}

                  <div className="flex flex-wrap items-center gap-2 pt-1">
                    <button
                      onClick={() => setExpandedId(expandedId === f.id ? null : f.id)}
                      className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200"
                    >
                      {expandedId === f.id ? "Hide XAI Evidence" : "Explain Why Flagged"}
                    </button>
                    {f.status === "ACTIVE" && (
                      <>
                        <button
                          onClick={() => setConfirmState({ open: true, type: "quarantine", item: f })}
                          className="px-3 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-500 text-xs font-semibold text-white"
                        >
                          Quarantine
                        </button>
                        <button
                          onClick={() => api.whitelistFinding(f.id).then(reloadTables)}
                          className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-300"
                        >
                          Whitelist
                        </button>
                      </>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )
        ) : quarantine.length === 0 ? (
          <p className="text-xs text-slate-400 py-4">Quarantine vault is empty.</p>
        ) : (
          <div className="space-y-2.5">
            {quarantine.map((q) => (
              <div key={q.id} className="rounded-xl bg-slate-900/75 border border-slate-800 p-4 flex flex-wrap items-center justify-between gap-3">
                <div className="space-y-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-bold text-white">{q.item_name}</span>
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-cyan-300">{q.status}</span>
                  </div>
                  <div className="text-[11px] font-mono text-slate-400 truncate">Original: {q.original_path}</div>
                  <div className="text-[10px] font-mono text-slate-500 truncate">SHA-256: {q.sha256}</div>
                </div>
                {q.status === "QUARANTINED" && (
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setConfirmState({ open: true, type: "restore", item: q })}
                      className="px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-xs font-semibold text-white flex items-center gap-1"
                    >
                      <RotateCcw className="w-3.5 h-3.5" /> Restore
                    </button>
                    <button
                      onClick={() => setConfirmState({ open: true, type: "purge", item: q })}
                      className="px-3 py-1.5 rounded-lg bg-red-600/80 hover:bg-red-500 text-xs font-semibold text-white flex items-center gap-1"
                    >
                      <Trash2 className="w-3.5 h-3.5" /> Purge
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      <ConfirmModal
        open={confirmState.open}
        danger={confirmState.type === "purge"}
        title={
          confirmState.type === "quarantine"
            ? "Confirm Safe Quarantine"
            : confirmState.type === "restore"
            ? "Verify & Restore Quarantined Item"
            : "Permanently Purge Quarantined Item"
        }
        description={
          confirmState.type === "quarantine"
            ? "Isolates the target item into the restricted Quarantine Vault with SHA-256 integrity recording."
            : confirmState.type === "restore"
            ? "Verifies stored SHA-256 digest before restoring the item to its original location."
            : "Permanently deletes the quarantined artifact. This cannot be undone."
        }
        details={
          confirmState.item
            ? [
                `Target: ${confirmState.item.target_name || confirmState.item.item_name}`,
                `SHA-256: ${confirmState.item.sha256}`,
              ]
            : []
        }
        confirmLabel={confirmState.type === "purge" ? "Permanently Purge" : "Confirm"}
        onConfirm={handleConfirmAction}
        onCancel={() => setConfirmState({ open: false, type: "quarantine", item: null })}
      />
    </div>
  );
};
