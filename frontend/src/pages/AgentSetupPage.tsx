import React, { useEffect, useState } from "react";
import { Check, Copy, Download, Layers, Terminal } from "lucide-react";
import { useTelemetry } from "../contexts/SystemTelemetryContext";
import { api } from "../services/api";

const ARCH_VIEWS: Record<string, { title: string; flow: string[] }> = {
  live: {
    title: "Live Local Agent Telemetry Architecture",
    flow: [
      "OS Kernel & Hardware (psutil / WMI / Thermal)",
      "Local Python Agent (local-agent/agent.py, localhost-only)",
      "Authenticated REST + X-Agent-Token (/api/agent/telemetry)",
      "FastAPI Backend + SQLite/PostgreSQL + XGBoost/TreeSHAP",
      "WebSocket 1Hz Stream (/ws/telemetry) → React Dashboard",
    ],
  },
  simulation: {
    title: "Deterministic Simulation & Fault Injection Pipeline",
    flow: [
      "Simulation Control Center (10 Seeded Scenarios)",
      "Physics-Coupled Telemetry Simulator (CPU/RAM/Disk/Thermal)",
      "Explicit SIMULATION DATA Tagging (never mixed with LIVE)",
      "ML Diagnostic + CausalMind Counterfactual Engine",
      "React Observability UI + Evaluation Comparison",
    ],
  },
  security: {
    title: "Zero-Execution Static & Behavioral Security Pipeline",
    flow: [
      "Upload / Authorized Directory / Process Snapshot",
      "SHA-256 Digest + Shannon Entropy H(X) + Byte Signatures",
      "PE Header & Section Parser (pefile, non-executing)",
      "Static PE XGBoost Classifier (Domain-Separated Schema)",
      "Reversible Quarantine Vault (SHA-256 Verified Restore)",
    ],
  },
};

const VIVA_QA = [
  {
    domain: "Operating Systems",
    q: "Why can't a browser read CPU temperature or raw processes directly?",
    a: "Browsers execute inside a strict security sandbox without direct access to kernel APIs, /proc, or WMI. IntelliSys AI bridges this cleanly via an authenticated localhost-only Python agent using psutil and read-only WMI queries.",
  },
  {
    domain: "Machine Learning & XAI",
    q: "How do you avoid data leakage and ensure explainability?",
    a: "Thermal forecasting uses chronological train/test splits; bottleneck classification uses stratified 80/20 splits; static PE malware uses a separate schema from process/memory telemetry; and XGBoost TreeSHAP (pred_contribs=True) computes exact Shapley feature contributions.",
  },
  {
    domain: "CausalMind AI",
    q: "How is CausalMind different from standard correlation monitoring?",
    a: "CausalMind distinguishes observed correlation from lagged temporal dependency and structural causal hypotheses, then tests counterfactual interventions P(Health | do(X=x)) and logs actual post-intervention prediction errors.",
  },
  {
    domain: "Cybersecurity",
    q: "Is high Shannon entropy alone proof of malware?",
    a: "No. Compressed archives, encrypted assets, and legitimate packed installers also exhibit high entropy (>7.2). IntelliSys AI treats entropy strictly as one heuristic signal alongside digital signatures, PE sections, and byte rules.",
  },
];

export const AgentSetupPage: React.FC = () => {
  const { liveAgentConnected, notify } = useTelemetry();
  const [settingsInfo, setSettingsInfo] = useState<any>(null);
  const [archView, setArchView] = useState<"live" | "simulation" | "security">("live");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    api.getSettings().then(setSettingsInfo).catch(() => {});
  }, []);

  const setupCmd = `cd local-agent\npip install -r requirements.txt\npython agent.py`;

  const copyCmd = () => {
    navigator.clipboard.writeText(setupCmd);
    setCopied(true);
    notify("success", "Copied Setup Commands");
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-6">
      <div className="glass-card rounded-2xl p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-cyan-300 text-xs font-mono uppercase tracking-wider">
            <Terminal className="w-4 h-4" /> Local Python Agent Setup & Academic Viva Docs
          </div>
          <h1 className="text-2xl font-bold text-white mt-1">Connect Your Real Laptop via Local Agent</h1>
          <p className="text-xs text-slate-400 mt-1">
            Status:{" "}
            <span className={liveAgentConnected ? "text-emerald-400 font-semibold" : "text-amber-300 font-semibold"}>
              {liveAgentConnected ? "PAIRED & STREAMING LIVE" : "NOT CONNECTED (Run agent.py locally)"}
            </span>
          </p>
        </div>

        <a
          href="/api/agent/download"
          className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-white text-xs font-bold flex items-center gap-2 transition shrink-0"
        >
          <Download className="w-4 h-4" /> Download agent.py
        </a>
      </div>

      {/* Pairing & Run Commands */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-card rounded-2xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">1. Quick Start Commands</h2>
            <button onClick={copyCmd} className="text-xs text-cyan-300 flex items-center gap-1 hover:underline">
              {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />} Copy
            </button>
          </div>
          <pre className="bg-slate-950 border border-slate-800 rounded-xl p-4 text-xs font-mono text-emerald-300 overflow-x-auto">
            {setupCmd}
          </pre>
          <div className="text-xs font-mono text-slate-400 bg-slate-900/70 p-3 rounded-xl border border-slate-800">
            Pairing Token (dev): <span className="text-cyan-300">{settingsInfo?.pairing_token_dev || "intellisys-local-dev-token-2026"}</span>
          </div>
        </div>

        {/* Interactive Architecture Diagram */}
        <div className="glass-card rounded-2xl p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-white flex items-center gap-2">
              <Layers className="w-4 h-4 text-violet-400" /> System Architecture Flow
            </h2>
            <div className="flex gap-1">
              {(["live", "simulation", "security"] as const).map((k) => (
                <button
                  key={k}
                  onClick={() => setArchView(k)}
                  className={`px-2.5 py-1 rounded-lg text-[10px] font-mono uppercase ${
                    archView === k ? "bg-violet-600 text-white" : "bg-slate-900 text-slate-400"
                  }`}
                >
                  {k}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2 pt-1">
            {ARCH_VIEWS[archView].flow.map((step, idx) => (
              <div key={step} className="flex items-center gap-2.5">
                <span className="w-6 h-6 rounded-lg bg-cyan-500/15 border border-cyan-500/30 text-cyan-300 font-mono text-[11px] flex items-center justify-center shrink-0">
                  {idx + 1}
                </span>
                <div className="flex-1 bg-slate-900/80 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200">
                  {step}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Viva Q&A */}
      <div className="glass-card rounded-2xl p-5 space-y-4">
        <h2 className="text-sm font-semibold text-white">B.Tech CSE Capstone Viva Preparation Q&A</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {VIVA_QA.map((item) => (
            <div key={item.q} className="p-4 rounded-xl bg-slate-900/75 border border-slate-800 space-y-1.5 text-xs">
              <span className="text-[10px] font-mono text-violet-300 uppercase">{item.domain}</span>
              <h3 className="font-bold text-white">{item.q}</h3>
              <p className="text-slate-300 leading-relaxed">{item.a}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
