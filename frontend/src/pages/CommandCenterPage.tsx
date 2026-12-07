import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Cpu,
  Download,
  Flame,
  HardDrive,
  MemoryStick,
  Network,
  ShieldCheck,
  Sparkles,
  Thermometer,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { HealthGauge } from "../components/HealthGauge";
import { useTelemetry } from "../contexts/SystemTelemetryContext";
import { api } from "../services/api";

export const CommandCenterPage: React.FC = () => {
  const { currentFrame, history, mode, notify } = useTelemetry();
  const navigate = useNavigate();
  const [windowRange, setWindowRange] = useState<"1m" | "5m" | "1h" | "24h">("1m");
  const [thermalPred, setThermalPred] = useState<any>(null);
  const [windowedHistory, setWindowedHistory] = useState<any[]>([]);

  useEffect(() => {
    api.predictThermal("xgboost").then(setThermalPred).catch(() => {});
  }, [currentFrame?.scenario_name, mode]);

  useEffect(() => {
    if (windowRange === "1m") {
      setWindowedHistory(history);
      return;
    }
    api
      .getTelemetry(windowRange)
      .then((res) => {
        if (Array.isArray(res.history)) {
          setWindowedHistory(
            res.history.map((h: any) => ({
              time: new Date(h.timestamp).toLocaleTimeString([], { hour12: false, hour: "2-digit", minute: "2-digit", second: "2-digit" }),
              ...h,
            }))
          );
        }
      })
      .catch(() => {});
  }, [windowRange, history.length]);

  const m = currentFrame?.metrics;
  const chartData = windowRange === "1m" ? history : windowedHistory.length ? windowedHistory : history;

  const handlePowerCapCooldown = async () => {
    try {
      const res = await api.executeOptimization(["apply_power_profile"], true);
      notify("success", "Thermal Power Profile Applied", `Health Score delta: ${res.health_delta >= 0 ? "+" : ""}${res.health_delta} pts`);
      const pred = await api.predictThermal("xgboost");
      setThermalPred(pred);
    } catch (e: any) {
      notify("error", "Action Failed", e.message);
    }
  };

  if (!m) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 animate-pulse">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="glass-card h-36 rounded-2xl p-5 bg-slate-900/50" />
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Hero Health & System Status Strip */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <div className="xl:col-span-5 glass-card rounded-2xl p-5 flex flex-col sm:flex-row items-center gap-6">
          <HealthGauge score={m.health_score} size={146} />
          <div className="flex-1 space-y-2.5 text-center sm:text-left">
            <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2">
              <span className="text-[11px] font-mono uppercase tracking-wider px-2 py-0.5 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
                {currentFrame?.data_origin} TELEMETRY
              </span>
              {m.thermal_throttling && (
                <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-red-500/20 text-red-300 border border-red-500/40 animate-pulse">
                  THERMAL THROTTLING
                </span>
              )}
            </div>
            <h1 className="text-lg font-bold text-white">AI System Health Indicator</h1>
            <p className="text-xs text-slate-400 leading-relaxed">
              Weighted composite across CPU (20%), RAM (20%), Storage (15%), Thermal (20%), Process Anomalies (10%) & Security (15%).
            </p>
            <div className="flex flex-wrap justify-center sm:justify-start gap-2 pt-1">
              <button
                onClick={() => navigate("/diagnostics")}
                className="px-3.5 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-xs font-semibold text-white flex items-center gap-1.5 shadow-glowCyan transition"
              >
                Why Is My PC Slow? <ArrowRight className="w-3.5 h-3.5" />
              </button>
              <a
                href="/api/reports/system_health?format=pdf"
                className="px-3.5 py-2 rounded-xl bg-slate-800/90 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-slate-200 flex items-center gap-1.5 transition"
              >
                <Download className="w-3.5 h-3.5" /> PDF Report
              </a>
            </div>
          </div>
        </div>

        {/* Subsystem Quick Status + Penalties */}
        <div className="xl:col-span-7 glass-card rounded-2xl p-5 flex flex-col justify-between gap-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold text-white">Host Observability Matrix</h2>
              <p className="text-xs text-slate-400 font-mono">
                {currentFrame?.host_info?.cpu_model || "CPU"} • {currentFrame?.host_info?.gpu_name || "Integrated/Shared GPU"}
              </p>
            </div>
            <button
              onClick={() => navigate("/causalmind")}
              className="px-3 py-1.5 rounded-xl bg-violet-500/15 hover:bg-violet-500/25 border border-violet-500/35 text-violet-200 text-xs font-semibold flex items-center gap-1.5 transition"
            >
              <Sparkles className="w-3.5 h-3.5" /> Open CausalMind Twin
            </button>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-2.5">
            {[
              { label: "CPU Pressure", val: `${m.cpu_percent.toFixed(0)}%`, bad: m.cpu_percent > 80 },
              { label: "RAM Used", val: `${m.ram_percent.toFixed(0)}%`, bad: m.ram_percent > 82 },
              { label: "Disk Latency", val: m.disk_latency_ms != null ? `${m.disk_latency_ms} ms` : "N/A", bad: (m.disk_latency_ms ?? 0) > 15 },
              { label: "Thermal", val: m.cpu_temp_c != null ? `${m.cpu_temp_c}°C` : "Unexposed", bad: (m.cpu_temp_c ?? 0) > 85 },
              { label: "Net Down/Up", val: `${m.net_down_mbps}/${m.net_up_mbps}M`, bad: m.net_anomaly_score > 0.5 },
              { label: "Security", val: (m.active_security_findings ?? 0) > 0 ? `${m.active_security_findings} Alert` : "Clear", bad: (m.active_security_findings ?? 0) > 0 },
            ].map((s) => (
              <div
                key={s.label}
                className={`rounded-xl p-2.5 border ${
                  s.bad ? "bg-red-950/25 border-red-500/35" : "bg-slate-900/70 border-slate-800"
                }`}
              >
                <div className="text-[10px] uppercase tracking-wider text-slate-400">{s.label}</div>
                <div className={`mono-num text-sm font-bold mt-1 ${s.bad ? "text-red-300" : "text-slate-100"}`}>
                  {s.val}
                </div>
              </div>
            ))}
          </div>

          <p className="text-[11px] text-slate-500">
            Indicator Note: {currentFrame?.health_breakdown?.disclaimer || "Application-defined diagnostic indicator."} Thermal status: {currentFrame?.health_breakdown?.thermal_sensor_handling}.
          </p>
        </div>
      </div>

      {/* 4-Column KPI Telemetry Cards with Sparklines */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {/* CPU Card */}
        <div className="glass-card glass-card-hover rounded-2xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-cyan-300">
              <Cpu className="w-4 h-4" />
              <span className="text-xs font-semibold uppercase tracking-wider">CPU Utilization</span>
            </div>
            <span className="mono-num text-xs text-slate-400">
              {m.cpu_freq_ghz ? `${m.cpu_freq_ghz} GHz` : "Freq N/A"}
            </span>
          </div>
          <div className="flex items-baseline justify-between">
            <span className="mono-num text-2xl font-bold text-white">{m.cpu_percent.toFixed(1)}%</span>
            <span className="text-[11px] font-mono text-slate-400">{m.process_count} procs</span>
          </div>
          <div className="h-14">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData.slice(-24)}>
                <Area type="monotone" dataKey="cpu_percent" stroke="#06B6D4" fill="#06B6D4" fillOpacity={0.18} strokeWidth={2} isAnimationActive={false} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Thermal Card */}
        <div className="glass-card glass-card-hover rounded-2xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-amber-300">
              <Thermometer className="w-4 h-4" />
              <span className="text-xs font-semibold uppercase tracking-wider">Package Thermal</span>
            </div>
            <span className="mono-num text-xs text-slate-400">{m.fan_rpm ? `${m.fan_rpm} RPM` : "Fan N/A"}</span>
          </div>
          <div className="flex items-baseline justify-between">
            <span className={`mono-num text-2xl font-bold ${(m.cpu_temp_c ?? 0) >= 90 ? "text-red-400" : "text-white"}`}>
              {m.cpu_temp_c != null ? `${m.cpu_temp_c.toFixed(1)}°C` : "Null (N/A)"}
            </span>
            <span className={`text-[11px] font-mono ${m.thermal_throttling ? "text-red-400" : "text-emerald-400"}`}>
              {m.cpu_temp_c == null ? "Sensor Unexposed" : m.thermal_throttling ? "THROTTLING" : "TjMax 100°C"}
            </span>
          </div>
          <div className="h-14">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData.slice(-24)}>
                <Area type="monotone" dataKey="cpu_temp_c" stroke="#F59E0B" fill="#F59E0B" fillOpacity={0.18} strokeWidth={2} isAnimationActive={false} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* RAM Card */}
        <div className="glass-card glass-card-hover rounded-2xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-violet-300">
              <MemoryStick className="w-4 h-4" />
              <span className="text-xs font-semibold uppercase tracking-wider">Memory & Swap</span>
            </div>
            <span className="mono-num text-xs text-slate-400">Swap {m.swap_percent.toFixed(0)}%</span>
          </div>
          <div className="flex items-baseline justify-between">
            <span className="mono-num text-2xl font-bold text-white">{m.ram_percent.toFixed(1)}%</span>
            <span className="text-[11px] font-mono text-slate-400">
              {m.ram_used_gb} / {m.ram_total_gb} GB
            </span>
          </div>
          <div className="h-14">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData.slice(-24)}>
                <Area type="monotone" dataKey="ram_percent" stroke="#8B5CF6" fill="#8B5CF6" fillOpacity={0.2} strokeWidth={2} isAnimationActive={false} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Storage & Network Card */}
        <div className="glass-card glass-card-hover rounded-2xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-emerald-300">
              <HardDrive className="w-4 h-4" />
              <span className="text-xs font-semibold uppercase tracking-wider">Storage & I/O</span>
            </div>
            <span className="mono-num text-xs text-slate-400">
              {m.disk_latency_ms != null ? `${m.disk_latency_ms} ms` : "Lat N/A"}
            </span>
          </div>
          <div className="flex items-baseline justify-between">
            <span className="mono-num text-2xl font-bold text-white">{m.disk_percent.toFixed(1)}%</span>
            <span className="text-[11px] font-mono text-slate-400">
              R {m.disk_read_mbps} / W {m.disk_write_mbps} MB/s
            </span>
          </div>
          <div className="h-14">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData.slice(-24)}>
                <Area type="monotone" dataKey="disk_percent" stroke="#10B981" fill="#10B981" fillOpacity={0.18} strokeWidth={2} isAnimationActive={false} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Time Window Tabs + Dual Real-Time Charts */}
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-white flex items-center gap-2">
          <Activity className="w-4 h-4 text-cyan-400" />
          Real-Time Multi-Subsystem Telemetry Streams
        </h2>
        <div className="flex items-center gap-1 bg-slate-900/90 border border-slate-800 rounded-xl p-1">
          {(["1m", "5m", "1h", "24h"] as const).map((w) => (
            <button
              key={w}
              onClick={() => setWindowRange(w)}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-mono transition ${
                windowRange === w ? "bg-cyan-500/20 text-cyan-300" : "text-slate-400 hover:text-white"
              }`}
            >
              {w}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Chart A: Thermal Dynamics */}
        <div className="glass-card rounded-2xl p-5">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h3 className="text-sm font-semibold text-white">Thermal Dynamics & Throttling Threshold</h3>
              <p className="text-xs text-slate-400">CPU vs GPU Temperature (°C) with 92°C throttle guard line</p>
            </div>
            <span className="text-[11px] font-mono text-amber-300">
              Slope: {m.temp_slope >= 0 ? "+" : ""}{m.temp_slope}°C/m
            </span>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                <XAxis dataKey="time" tick={{ fill: "#64748B", fontSize: 10 }} minTickGap={24} />
                <YAxis domain={[30, 105]} tick={{ fill: "#64748B", fontSize: 10 }} unit="°C" />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0F172A", border: "1px solid rgba(56,189,248,0.25)", borderRadius: 12, fontSize: 12 }}
                />
                <ReferenceLine y={92} stroke="#EF4444" strokeDasharray="4 4" label={{ value: "92°C Throttle", fill: "#EF4444", fontSize: 10 }} />
                <Line type="monotone" dataKey="cpu_temp_c" name="CPU Temp (°C)" stroke="#F59E0B" strokeWidth={2.2} dot={false} isAnimationActive={false} />
                <Line type="monotone" dataKey="gpu_temp_c" name="GPU Temp (°C)" stroke="#06B6D4" strokeWidth={1.8} dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Chart B: Compute & Memory Contention */}
        <div className="glass-card rounded-2xl p-5">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h3 className="text-sm font-semibold text-white">Compute, Memory & Disk Queue Contention</h3>
              <p className="text-xs text-slate-400">Simultaneous CPU %, RAM %, and Disk Latency (ms)</p>
            </div>
            <span className="text-[11px] font-mono text-cyan-300 flex items-center gap-1">
              <Network className="w-3.5 h-3.5" /> {m.net_down_mbps}↓ / {m.net_up_mbps}↑ Mbps
            </span>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                <XAxis dataKey="time" tick={{ fill: "#64748B", fontSize: 10 }} minTickGap={24} />
                <YAxis domain={[0, 100]} tick={{ fill: "#64748B", fontSize: 10 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0F172A", border: "1px solid rgba(56,189,248,0.25)", borderRadius: 12, fontSize: 12 }}
                />
                <Line type="monotone" dataKey="cpu_percent" name="CPU %" stroke="#06B6D4" strokeWidth={2} dot={false} isAnimationActive={false} />
                <Line type="monotone" dataKey="ram_percent" name="RAM %" stroke="#8B5CF6" strokeWidth={2} dot={false} isAnimationActive={false} />
                <Line type="monotone" dataKey="disk_latency_ms" name="Disk Latency (ms)" stroke="#10B981" strokeWidth={1.8} dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* AI Thermal Predictor Banner Card */}
      <div className="glass-card rounded-2xl p-5 flex flex-col lg:flex-row items-start lg:items-center justify-between gap-4 border-amber-500/20">
        <div className="flex items-start gap-3.5">
          <div className="p-3 rounded-xl bg-amber-500/15 text-amber-300 border border-amber-500/30">
            <Flame className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-semibold text-white">AI Thermal Anomaly & Overheating Forecaster</h3>
              {thermalPred && (
                <span
                  className={`text-[10px] font-mono px-2 py-0.5 rounded border ${
                    thermalPred.risk_level === "CRITICAL"
                      ? "bg-red-500/20 text-red-300 border-red-500/40"
                      : thermalPred.risk_level === "WARNING"
                      ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
                      : "bg-emerald-500/20 text-emerald-300 border-emerald-500/40"
                  }`}
                >
                  {thermalPred.risk_level}
                </span>
              )}
            </div>
            <p className="text-xs text-slate-300 mt-1">
              {thermalPred
                ? thermalPred.current_temp_c != null
                  ? `30s Forecast: ${thermalPred.pred_30s_c}°C | 60s Forecast: ${thermalPred.pred_60s_c}°C (±${thermalPred.uncertainty_c}°C) — ${thermalPred.explanation}`
                  : thermalPred.explanation
                : "Loading thermal forecast model..."}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <button
            onClick={handlePowerCapCooldown}
            className="px-4 py-2 rounded-xl bg-amber-500/20 hover:bg-amber-500/30 border border-amber-500/40 text-amber-200 text-xs font-semibold transition flex items-center gap-1.5"
          >
            <ShieldCheck className="w-4 h-4" /> Apply Thermal Power-Limit
          </button>
          <button
            onClick={() => navigate("/thermal")}
            className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-medium transition"
          >
            Deep Thermal View
          </button>
        </div>
      </div>
    </div>
  );
};
