import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api } from "../services/api";
import { HistoryPoint, ScenarioMeta, TelemetryFrame, ToastMessage } from "../types/telemetry";

interface SystemTelemetryContextValue {
  mode: "LIVE" | "SIMULATION";
  liveAgentConnected: boolean;
  wsConnected: boolean;
  scenario: string;
  intensity: number;
  scenarios: Record<string, ScenarioMeta>;
  currentFrame: TelemetryFrame | null;
  history: HistoryPoint[];
  toasts: ToastMessage[];
  presentationOpen: boolean;
  investigatorOpen: boolean;
  setPresentationOpen: (open: boolean) => void;
  setInvestigatorOpen: (open: boolean) => void;
  notify: (type: ToastMessage["type"], title: string, detail?: string) => void;
  dismissToast: (id: string) => void;
  switchMode: (mode: "LIVE" | "SIMULATION") => Promise<void>;
  activateScenario: (scenario: string, intensity?: number) => Promise<void>;
  resetScenario: () => Promise<void>;
  refreshNow: () => Promise<void>;
}

const SystemTelemetryContext = createContext<SystemTelemetryContextValue | undefined>(undefined);

export const SystemTelemetryProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [mode, setMode] = useState<"LIVE" | "SIMULATION">("LIVE");
  const [liveAgentConnected, setLiveAgentConnected] = useState(true);
  const [wsConnected, setWsConnected] = useState(false);
  const [scenario, setScenario] = useState("normal_workload");
  const [intensity, setIntensity] = useState(1.0);
  const [scenarios, setScenarios] = useState<Record<string, ScenarioMeta>>({});
  const [currentFrame, setCurrentFrame] = useState<TelemetryFrame | null>(null);
  const [history, setHistory] = useState<HistoryPoint[]>([]);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);
  const [presentationOpen, setPresentationOpen] = useState(false);
  const [investigatorOpen, setInvestigatorOpen] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const notify = useCallback((type: ToastMessage["type"], title: string, detail?: string) => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    setToasts((prev) => [{ id, type, title, detail }, ...prev].slice(0, 5));
    setTimeout(() => dismissToast(id), 4500);
  }, [dismissToast]);

  const toHistoryPoint = (frame: TelemetryFrame): HistoryPoint => {
    const m = frame.metrics;
    const d = new Date(frame.timestamp);
    const time = d.toLocaleTimeString([], { hour12: false, hour: "2-digit", minute: "2-digit", second: "2-digit" });
    return {
      time,
      cpu_percent: m.cpu_percent,
      ram_percent: m.ram_percent,
      disk_percent: m.disk_percent,
      disk_latency_ms: m.disk_latency_ms ?? 0,
      cpu_temp_c: m.cpu_temp_c,
      gpu_temp_c: m.gpu_temp_c,
      net_down_mbps: m.net_down_mbps,
      net_up_mbps: m.net_up_mbps,
      health_score: m.health_score,
    };
  };

  const refreshNow = useCallback(async () => {
    try {
      const [ov, tel] = await Promise.all([api.getOverview(), api.getTelemetry("1m")]);
      setMode(ov.mode);
      setLiveAgentConnected(ov.live_agent_connected);
      setScenario(ov.scenario);
      setIntensity(ov.intensity);
      setScenarios(ov.available_scenarios || {});
      if (ov.current_frame) setCurrentFrame(ov.current_frame);
      if (Array.isArray(tel.history)) {
        const pts: HistoryPoint[] = tel.history.map((h: any) => ({
          time: new Date(h.timestamp).toLocaleTimeString([], { hour12: false, hour: "2-digit", minute: "2-digit", second: "2-digit" }),
          cpu_percent: h.cpu_percent ?? 0,
          ram_percent: h.ram_percent ?? 0,
          disk_percent: h.disk_percent ?? 0,
          disk_latency_ms: h.disk_latency_ms ?? 0,
          cpu_temp_c: h.cpu_temp_c,
          gpu_temp_c: h.gpu_temp_c,
          net_down_mbps: h.net_down_mbps ?? 0,
          net_up_mbps: h.net_up_mbps ?? 0,
          health_score: h.health_score ?? 0,
        }));
        setHistory(pts.slice(-90));
      }
    } catch {
      // Backend may still be booting
    }
  }, []);

  useEffect(() => {
    refreshNow();
  }, [refreshNow]);

  useEffect(() => {
    let closedByUser = false;
    let reconnectTimer: ReturnType<typeof setTimeout>;

    const connect = () => {
      const proto = window.location.protocol === "https:" ? "wss" : "ws";
      const wsUrl = `${proto}://${window.location.host}/ws/telemetry`;
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => setWsConnected(true);
      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === "telemetry" && msg.frame) {
            setMode(msg.mode);
            setLiveAgentConnected(Boolean(msg.live_agent_connected));
            setCurrentFrame(msg.frame);
            if (msg.frame.scenario_name && msg.mode === "SIMULATION") {
              setScenario(msg.frame.scenario_name);
            }
            setHistory((prev) => [...prev.slice(-89), toHistoryPoint(msg.frame)]);
          }
        } catch {
          // ignore malformed frame
        }
      };
      ws.onclose = () => {
        setWsConnected(false);
        if (!closedByUser) {
          reconnectTimer = setTimeout(connect, 2500);
        }
      };
      ws.onerror = () => ws.close();
    };

    connect();
    return () => {
      closedByUser = true;
      clearTimeout(reconnectTimer);
      wsRef.current?.close();
    };
  }, []);

  const switchMode = async (nextMode: "LIVE" | "SIMULATION") => {
    const res = await api.switchMode(nextMode);
    setMode(res.mode);
    setLiveAgentConnected(res.live_agent_connected);
    await refreshNow();
    if (nextMode === "LIVE" && !res.live_agent_connected) {
      notify("warning", "Live Agent Not Detected Yet", "Run `python agent.py` in local-agent/ to stream real OS metrics.");
    } else {
      notify("info", `Switched to ${nextMode} Mode`);
    }
  };

  const activateScenario = async (nextScenario: string, nextIntensity = 1.0) => {
    const res = await api.configureSimulation(nextScenario, nextIntensity, 42, 120);
    setScenario(res.scenario);
    setIntensity(res.intensity);
    if (res.frame) {
      setCurrentFrame(res.frame);
    }
    await refreshNow();
    notify("info", "Fault Scenario Active", scenarios[nextScenario]?.label || nextScenario);
  };

  const resetScenario = async () => {
    const res = await api.resetSimulation();
    setScenario(res.scenario);
    setIntensity(1.0);
    await refreshNow();
    notify("success", "Simulation Reset", "Restored normal baseline workload.");
  };

  return (
    <SystemTelemetryContext.Provider
      value={{
        mode,
        liveAgentConnected,
        wsConnected,
        scenario,
        intensity,
        scenarios,
        currentFrame,
        history,
        toasts,
        presentationOpen,
        investigatorOpen,
        setPresentationOpen,
        setInvestigatorOpen,
        notify,
        dismissToast,
        switchMode,
        activateScenario,
        resetScenario,
        refreshNow,
      }}
    >
      {children}
    </SystemTelemetryContext.Provider>
  );
};

export function useTelemetry() {
  const ctx = useContext(SystemTelemetryContext);
  if (!ctx) throw new Error("useTelemetry must be used inside SystemTelemetryProvider");
  return ctx;
}
