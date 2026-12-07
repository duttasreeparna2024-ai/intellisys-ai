import React, { useState } from "react";
import { NavLink } from "react-router-dom";
import {
  Activity,
  Bot,
  BrainCircuit,
  ChevronLeft,
  ChevronRight,
  Cpu,
  Flame,
  FlaskConical,
  Gauge,
  History,
  ListChecks,
  MessageSquareCode,
  Presentation,
  Radio,
  RotateCcw,
  Send,
  Settings,
  ShieldAlert,
  Sparkles,
  Terminal,
  X,
  Zap,
} from "lucide-react";
import { useTelemetry } from "../contexts/SystemTelemetryContext";
import { api } from "../services/api";

const NAV_ITEMS = [
  { to: "/", label: "Command Center", icon: Activity },
  { to: "/diagnostics", label: "Why Is My PC Slow?", icon: BrainCircuit },
  { to: "/thermal", label: "Thermal Intelligence", icon: Flame },
  { to: "/security", label: "AI Malware Scanner", icon: ShieldAlert },
  { to: "/processes", label: "Process Inspector", icon: Cpu },
  { to: "/optimizer", label: "Accelerator & Arena", icon: Zap },
  { to: "/causalmind", label: "CausalMind Twin Lab", icon: Sparkles },
  { to: "/simulation", label: "Simulation & Incidents", icon: History },
  { to: "/research", label: "ML Research Lab", icon: FlaskConical },
  { to: "/agent-setup", label: "Agent & Viva Docs", icon: Terminal },
  { to: "/settings", label: "Settings & Privacy", icon: Settings },
];

export const ShellLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [collapsed, setCollapsed] = useState(false);
  const {
    mode,
    liveAgentConnected,
    wsConnected,
    scenario,
    scenarios,
    currentFrame,
    toasts,
    dismissToast,
    switchMode,
    activateScenario,
    resetScenario,
    setPresentationOpen,
    investigatorOpen,
    setInvestigatorOpen,
  } = useTelemetry();

  const [nlQuestion, setNlQuestion] = useState("");
  const [nlLoading, setNlLoading] = useState(false);
  const [nlMessages, setNlMessages] = useState<Array<{ role: "user" | "ai"; text: string; citations?: string[] }>>([
    {
      role: "ai",
      text: "Ask me anything about your system's current health, RAM pressure, thermals, security alerts, or safest optimizations. All answers are grounded strictly in live/simulated telemetry.",
    },
  ]);

  const handleAsk = async (preset?: string) => {
    const q = (preset ?? nlQuestion).trim();
    if (!q) return;
    setNlQuestion("");
    setNlMessages((prev) => [...prev, { role: "user", text: q }]);
    setNlLoading(true);
    try {
      const res = await api.askInvestigator(q);
      setNlMessages((prev) => [...prev, { role: "ai", text: res.answer, citations: res.citations }]);
    } catch (e: any) {
      setNlMessages((prev) => [...prev, { role: "ai", text: `Error querying investigator: ${e.message}` }]);
    } finally {
      setNlLoading(false);
    }
  };

  const m = currentFrame?.metrics;
  const host = currentFrame?.host_info;
  const health = m?.health_score ?? 0;

  return (
    <div className="min-h-screen flex bg-[#070B14] text-slate-100">
      {/* Sidebar */}
      <aside
        className={`sticky top-0 h-screen flex flex-col border-r border-cyan-500/15 bg-[#090E1B]/95 backdrop-blur-xl transition-all duration-200 z-30 ${
          collapsed ? "w-[74px]" : "w-[260px]"
        }`}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-cyan-500/15">
          {!collapsed && (
            <div className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-cyan-500 to-violet-600 flex items-center justify-center shadow-glowCyan">
                <Gauge className="w-5 h-5 text-white" />
              </div>
              <div>
                <div className="flex items-center gap-1.5">
                  <span className="font-bold text-sm tracking-tight text-white">IntelliSys AI</span>
                  <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
                    v2.4
                  </span>
                </div>
                <p className="text-[10px] text-violet-300/90 font-medium">B.Tech CSE Capstone</p>
              </div>
            </div>
          )}
          <button
            onClick={() => setCollapsed(!collapsed)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800/70 transition"
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto py-3 px-2.5 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-medium transition-all ${
                    isActive
                      ? "bg-gradient-to-r from-cyan-500/20 to-violet-500/15 text-cyan-300 border border-cyan-500/30 shadow-glowCyan"
                      : "text-slate-400 hover:text-slate-100 hover:bg-slate-800/50 border border-transparent"
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </NavLink>
            );
          })}
        </nav>

        {!collapsed && (
          <div className="p-3 border-t border-cyan-500/15 space-y-2">
            <button
              onClick={() => setPresentationOpen(true)}
              className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl bg-gradient-to-r from-violet-600/80 to-cyan-600/80 hover:from-violet-500 hover:to-cyan-500 text-white text-xs font-semibold shadow-glowViolet transition"
            >
              <Presentation className="w-4 h-4" />
              Interview Viva Mode
            </button>
            <div className="text-[10px] text-slate-500 font-mono text-center">
              WS: {wsConnected ? "STREAMING 1Hz" : "POLLING"} | CausalMind
            </div>
          </div>
        )}
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Status Header */}
        <header className="sticky top-0 z-20 min-h-16 px-4 lg:px-6 py-2.5 border-b border-cyan-500/15 bg-[#070B14]/85 backdrop-blur-xl flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5">
            {/* Mode Switch Pill */}
            <div className="flex items-center rounded-xl bg-slate-900/90 border border-slate-700/70 p-0.5">
              <button
                onClick={() => switchMode("SIMULATION")}
                className={`px-3 py-1.5 rounded-lg text-[11px] font-semibold transition flex items-center gap-1.5 ${
                  mode === "SIMULATION"
                    ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                <Radio className="w-3.5 h-3.5" />
                SIMULATION DATA
              </button>
              <button
                onClick={() => switchMode("LIVE")}
                className={`px-3 py-1.5 rounded-lg text-[11px] font-semibold transition flex items-center gap-1.5 ${
                  mode === "LIVE"
                    ? liveAgentConnected
                      ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                      : "bg-amber-500/20 text-amber-300 border border-amber-500/40"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                <span
                  className={`w-2 h-2 rounded-full ${
                    liveAgentConnected ? "bg-emerald-400 animate-pulse" : "bg-slate-500"
                  }`}
                />
                {liveAgentConnected ? "LIVE AGENT: CONNECTED" : "LIVE AGENT"}
              </button>
            </div>

            {/* Fault Injection Dropdown in Simulation Mode */}
            {mode === "SIMULATION" && (
              <div className="flex items-center gap-1.5">
                <select
                  aria-label="Fault Injection Scenario"
                  value={scenario}
                  onChange={(e) => activateScenario(e.target.value, 1.1)}
                  className="bg-slate-900/95 border border-cyan-500/25 text-xs text-slate-200 rounded-xl px-3 py-1.5 focus:outline-none focus:border-cyan-400"
                >
                  {Object.entries(scenarios).map(([key, meta]) => (
                    <option key={key} value={key}>
                      {key === "normal_workload" ? "Workload: Normal" : `Inject: ${meta.label}`}
                    </option>
                  ))}
                </select>
                {scenario !== "normal_workload" && (
                  <button
                    onClick={resetScenario}
                    className="p-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-slate-300"
                    title="Reset Simulation to Normal"
                  >
                    <RotateCcw className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            )}

            {/* Host Spec Strip */}
            <div className="hidden xl:flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-900/60 border border-slate-800 text-[11px] font-mono text-slate-400">
              <span>{host?.os_name || "OS"}</span>
              <span className="text-slate-600">|</span>
              <span>{host?.cpu_cores || "--"} Cores</span>
              <span className="text-slate-600">|</span>
              <span>{host?.total_ram_gb || "--"} GB RAM</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => setInvestigatorOpen(true)}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-violet-500/15 hover:bg-violet-500/25 border border-violet-500/35 text-violet-200 text-xs font-medium transition"
            >
              <MessageSquareCode className="w-3.5 h-3.5" />
              Ask AI Investigator
            </button>

            <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-900/80 border border-cyan-500/20">
              <span className="text-[10px] uppercase tracking-wider text-slate-400">Health</span>
              <span
                className={`mono-num text-sm font-bold ${
                  health >= 80 ? "text-emerald-400" : health >= 55 ? "text-amber-400" : "text-red-400"
                }`}
              >
                {Math.round(health)}/100
              </span>
            </div>
          </div>
        </header>

        {/* Explicit Origin Banner */}
        <div
          className={`px-6 py-1.5 text-[11px] font-mono flex items-center justify-between border-b ${
            mode === "LIVE"
              ? "bg-emerald-950/30 border-emerald-500/20 text-emerald-300"
              : "bg-cyan-950/25 border-cyan-500/15 text-cyan-300"
          }`}
        >
          <span>
            {mode === "LIVE"
              ? liveAgentConnected
                ? `LIVE HARDWARE TELEMETRY — Host: ${host?.hostname || "Localhost"} | Stream active`
                : "LIVE MODE SELECTED — Waiting for local agent heartbeat (`python local-agent/agent.py`)"
              : `SIMULATION DATA MODE — Deterministic Physics Twin (${scenarios[scenario]?.label || scenario})`}
          </span>
          <span className="hidden sm:inline text-slate-400">
            Last frame: {currentFrame ? new Date(currentFrame.timestamp).toLocaleTimeString() : "--:--:--"}
          </span>
        </div>

        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto">{children}</main>
      </div>

      {/* Natural Language Investigator Drawer */}
      {investigatorOpen && (
        <div className="fixed inset-y-0 right-0 z-50 w-full max-w-md bg-[#090F1E]/98 border-l border-violet-500/30 backdrop-blur-xl shadow-2xl flex flex-col">
          <div className="p-4 border-b border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-xl bg-violet-500/20 text-violet-300">
                <Bot className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-sm font-semibold text-white">Natural Language System Investigator</h3>
                <p className="text-[11px] text-slate-400">Grounded strictly in live telemetry & SQLite records</p>
              </div>
            </div>
            <button onClick={() => setInvestigatorOpen(false)} className="text-slate-400 hover:text-white p-1">
              <X className="w-5 h-5" />
            </button>
          </div>

          <div className="px-4 py-2 border-b border-slate-800/70 flex flex-wrap gap-1.5">
            {[
              "Why is my computer slow?",
              "Which process uses most RAM?",
              "Is my computer overheating?",
              "Show last security alerts",
              "Which optimization is safest?",
            ].map((q) => (
              <button
                key={q}
                onClick={() => handleAsk(q)}
                className="text-[11px] px-2.5 py-1 rounded-full bg-slate-800/80 hover:bg-violet-500/20 text-slate-300 hover:text-violet-200 border border-slate-700 transition"
              >
                {q}
              </button>
            ))}
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-3">
            {nlMessages.map((msg, i) => (
              <div
                key={i}
                className={`rounded-xl p-3 text-xs leading-relaxed ${
                  msg.role === "user"
                    ? "bg-cyan-500/15 border border-cyan-500/30 text-cyan-100 ml-8"
                    : "bg-slate-900/90 border border-slate-800 text-slate-200 mr-4"
                }`}
              >
                <p>{msg.text}</p>
                {msg.citations && msg.citations.length > 0 && (
                  <div className="mt-2 pt-2 border-t border-slate-800 text-[10px] font-mono text-violet-300">
                    Sources: {msg.citations.join(" | ")}
                  </div>
                )}
              </div>
            ))}
            {nlLoading && <div className="text-xs text-slate-400 font-mono">Querying telemetry & diagnostic tables...</div>}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleAsk();
            }}
            className="p-3 border-t border-slate-800 flex items-center gap-2"
          >
            <input
              value={nlQuestion}
              onChange={(e) => setNlQuestion(e.target.value)}
              placeholder="Ask about CPU, RAM, thermals, or threats..."
              className="flex-1 bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-violet-400"
            />
            <button
              type="submit"
              disabled={nlLoading}
              className="p-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white transition disabled:opacity-50"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      )}

      {/* Toast Notifications */}
      <div className="fixed bottom-4 right-4 z-50 space-y-2 max-w-sm">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`glass-card rounded-xl px-4 py-3 border flex items-start justify-between gap-3 shadow-xl ${
              t.type === "error"
                ? "border-red-500/40"
                : t.type === "warning"
                ? "border-amber-500/40"
                : t.type === "success"
                ? "border-emerald-500/40"
                : "border-cyan-500/40"
            }`}
          >
            <div>
              <p className="text-xs font-semibold text-white">{t.title}</p>
              {t.detail && <p className="text-[11px] text-slate-400 mt-0.5">{t.detail}</p>}
            </div>
            <button onClick={() => dismissToast(t.id)} className="text-slate-400 hover:text-white">
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
};
