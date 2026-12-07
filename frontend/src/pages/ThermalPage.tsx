import React, { useEffect, useState } from "react";
import { Flame, RefreshCw, ShieldCheck, Thermometer } from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useTelemetry } from "../contexts/SystemTelemetryContext";
import { api } from "../services/api";

export const ThermalPage: React.FC = () => {
  const { history, notify } = useTelemetry();
  const [modelName, setModelName] = useState<"xgboost" | "random_forest" | "ridge_temporal">("xgboost");
  const [prediction, setPrediction] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const runForecast = async (selected = modelName) => {
    setLoading(true);
    try {
      const res = await api.predictThermal(selected);
      setPrediction(res);
    } catch (e: any) {
      notify("error", "Thermal Forecast Error", e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runForecast();
  }, [modelName]);

  return (
    <div className="space-y-6">
      <div className="glass-card rounded-2xl p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-amber-300 text-xs font-mono uppercase tracking-wider">
            <Flame className="w-4 h-4" /> Multi-Horizon Thermal Intelligence
          </div>
          <h1 className="text-2xl font-bold text-white mt-1">CPU Thermal Forecasting & Anomaly Analysis</h1>
          <p className="text-xs text-slate-400 mt-1">
            Compares XGBoost, Random Forest, and Ridge temporal regressors across 30s, 60s, and 5m horizons with calibrated uncertainty intervals.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <select
            value={modelName}
            onChange={(e) => setModelName(e.target.value as any)}
            className="bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
          >
            <option value="xgboost">XGBoost Regressor</option>
            <option value="random_forest">Random Forest Regressor</option>
            <option value="ridge_temporal">Ridge Temporal Baseline</option>
          </select>
          <button
            onClick={() => runForecast()}
            disabled={loading}
            className="px-4 py-2 rounded-xl bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold flex items-center gap-1.5 transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} /> Forecast Now
          </button>
        </div>
      </div>

      {prediction && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              { label: "Current CPU Temp", val: prediction.current_temp_c, sub: prediction.sensor_status },
              { label: "+30s Forecast", val: prediction.pred_30s_c, sub: `±${prediction.uncertainty_c ?? "--"}°C` },
              { label: "+60s Forecast", val: prediction.pred_60s_c, sub: `±${prediction.uncertainty_c ?? "--"}°C` },
              { label: "+5m Horizon", val: prediction.pred_5m_c, sub: "Higher workload uncertainty" },
            ].map((card) => (
              <div key={card.label} className="glass-card rounded-2xl p-5">
                <div className="text-xs text-slate-400 uppercase tracking-wider">{card.label}</div>
                <div
                  className={`mono-num text-3xl font-bold mt-2 ${
                    (card.val ?? 0) >= 90 ? "text-red-400" : (card.val ?? 0) >= 78 ? "text-amber-300" : "text-cyan-300"
                  }`}
                >
                  {card.val != null ? `${card.val}°C` : "Null (N/A)"}
                </div>
                <div className="text-[11px] font-mono text-slate-400 mt-1 truncate">{card.sub}</div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            <div className="lg:col-span-7 glass-card rounded-2xl p-5">
              <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                <Thermometer className="w-4 h-4 text-amber-400" /> Historical Temperature Trajectory
              </h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={history}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                    <XAxis dataKey="time" tick={{ fill: "#64748B", fontSize: 10 }} minTickGap={24} />
                    <YAxis domain={[30, 105]} tick={{ fill: "#64748B", fontSize: 10 }} unit="°C" />
                    <Tooltip contentStyle={{ backgroundColor: "#0F172A", borderRadius: 12, fontSize: 12 }} />
                    <ReferenceLine y={92} stroke="#EF4444" strokeDasharray="4 4" />
                    <Line type="monotone" dataKey="cpu_temp_c" name="CPU Temp °C" stroke="#F59E0B" strokeWidth={2.2} dot={false} isAnimationActive={false} />
                    <Line type="monotone" dataKey="gpu_temp_c" name="GPU Temp °C" stroke="#06B6D4" strokeWidth={1.8} dot={false} isAnimationActive={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="lg:col-span-5 glass-card rounded-2xl p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-white">Evidence & Cooling Guidance</h3>
                <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-800 text-amber-300">
                  {prediction.risk_level}
                </span>
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">{prediction.explanation}</p>
              <ul className="space-y-2 text-xs text-slate-300">
                {prediction.recommendations?.map((r: string, i: number) => (
                  <li key={i} className="flex items-start gap-2 bg-slate-900/70 p-2.5 rounded-xl border border-slate-800">
                    <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                    <span>{r}</span>
                  </li>
                ))}
              </ul>
              {prediction.limitations && (
                <p className="text-[11px] text-slate-500 font-mono">{prediction.limitations}</p>
              )}
            </div>
          </div>

          {/* Offline Chronological Evaluation Benchmark */}
          {prediction.metrics_benchmark && (
            <div className="glass-card rounded-2xl p-5">
              <h3 className="text-sm font-semibold text-white mb-3">
                Chronological Test-Split Benchmark (MAE / RMSE / R²)
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400 font-mono">
                      <th className="py-2 pr-4">Horizon</th>
                      <th className="py-2 pr-4">Model</th>
                      <th className="py-2 pr-4">MAE (°C)</th>
                      <th className="py-2 pr-4">RMSE (°C)</th>
                      <th className="py-2">R² Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(prediction.metrics_benchmark).map(([horizon, models]: [string, any]) =>
                      Object.entries(models).map(([mKey, vals]: [string, any]) => (
                        <tr key={`${horizon}-${mKey}`} className="border-b border-slate-800/50">
                          <td className="py-2 pr-4 font-mono text-cyan-300">{horizon}</td>
                          <td className="py-2 pr-4 text-white">{mKey}</td>
                          <td className="py-2 pr-4 font-mono">{vals.mae}</td>
                          <td className="py-2 pr-4 font-mono">{vals.rmse}</td>
                          <td className="py-2 font-mono text-emerald-300">{vals.r2}</td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};
