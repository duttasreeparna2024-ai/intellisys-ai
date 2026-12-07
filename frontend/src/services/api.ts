import { z } from "zod";

const API_BASE = "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers || {}),
    },
    ...init,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore json parse failure
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const HealthResponseSchema = z.object({
  status: z.string(),
  app: z.string(),
  version: z.string(),
  mode: z.string(),
  live_agent_connected: z.boolean(),
  models_loaded: z.boolean(),
});

export const api = {
  getHealth: async () => HealthResponseSchema.parse(await request("/api/health")),
  getOverview: () => request<any>("/api/system/overview"),
  getTelemetry: (window = "1m") => request<any>(`/api/system/telemetry?window=${window}`),
  switchMode: (mode: "LIVE" | "SIMULATION") =>
    request<any>("/api/system/mode", { method: "POST", body: JSON.stringify({ mode }) }),
  getProcesses: (search = "", sortBy = "cpu_percent", order = "desc") =>
    request<any>(`/api/system/processes?search=${encodeURIComponent(search)}&sort_by=${sortBy}&order=${order}`),
  processAction: (pid: number, action: "lower_priority" | "terminate", confirmed: boolean) =>
    request<any>("/api/system/processes/action", {
      method: "POST",
      body: JSON.stringify({ pid, action, confirmed }),
    }),
  getScenarios: () => request<any>("/api/simulation/scenarios"),
  configureSimulation: (scenario: string, intensity = 1.0, seed = 42, duration_seconds = 120) =>
    request<any>("/api/simulation/configure", {
      method: "POST",
      body: JSON.stringify({ scenario, intensity, seed, duration_seconds }),
    }),
  resetSimulation: () => request<any>("/api/simulation/reset", { method: "POST" }),

  runDiagnostics: () => request<any>("/api/diagnostics/run", { method: "POST", body: JSON.stringify({}) }),
  getDiagnosticsHistory: () => request<any[]>("/api/diagnostics/history"),
  getDiagnosticDetail: (id: number) => request<any>(`/api/diagnostics/${id}`),

  predictThermal: (model_name = "xgboost") =>
    request<any>("/api/thermal/predict", { method: "POST", body: JSON.stringify({ model_name }) }),
  getThermalHistory: () => request<any[]>("/api/thermal/history"),

  runSecurityScan: (scan_mode: "quick" | "directory" | "deep", target_path?: string) =>
    request<any>("/api/security/scan", {
      method: "POST",
      body: JSON.stringify({ scan_mode, target_path }),
    }),
  uploadAnalyzeFile: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<any>("/api/security/upload-analyze", { method: "POST", body: fd });
  },
  getSecurityScans: () => request<any[]>("/api/security/scans"),
  getSecurityFindings: () => request<any[]>("/api/security/findings"),
  whitelistFinding: (id: number) => request<any>(`/api/security/whitelist/${id}`, { method: "POST" }),
  getQuarantine: () => request<any[]>("/api/security/quarantine"),
  quarantineItem: (payload: any) =>
    request<any>("/api/security/quarantine", { method: "POST", body: JSON.stringify(payload) }),
  restoreQuarantine: (quarantine_id: number) =>
    request<any>("/api/security/restore", { method: "POST", body: JSON.stringify({ quarantine_id, confirmed: true }) }),
  purgeQuarantine: (quarantine_id: number) =>
    request<any>("/api/security/purge", { method: "POST", body: JSON.stringify({ quarantine_id, confirmed: true }) }),

  auditOptimization: () => request<any>("/api/optimization/audit", { method: "POST" }),
  executeOptimization: (action_keys: string[], approved: boolean) =>
    request<any>("/api/optimization/execute", {
      method: "POST",
      body: JSON.stringify({ action_keys, approved }),
    }),
  getOptimizationHistory: () => request<any[]>("/api/optimization/history"),
  runBenchmark: () => request<any>("/api/benchmark/run", { method: "POST" }),

  getCausalGraph: () => request<any>("/api/causal/graph"),
  runCounterfactual: (intervention_key: string, intensity = 1.0) =>
    request<any>("/api/causal/counterfactual", {
      method: "POST",
      body: JSON.stringify({ intervention_key, intensity }),
    }),
  getRankedInterventions: () => request<any[]>("/api/causal/interventions"),
  validateIntervention: (intervention_key: string, approved: boolean) =>
    request<any>("/api/causal/validate", {
      method: "POST",
      body: JSON.stringify({ intervention_key, approved }),
    }),
  getCausalExperiments: () => request<any[]>("/api/causal/experiments"),

  getModels: () => request<any[]>("/api/models"),
  getModelEvaluations: () => request<any>("/api/models/evaluations"),
  getModelDrift: () => request<any>("/api/models/drift"),
  getResearchPapers: () => request<any>("/api/research/papers"),
  getDatasetEDA: (dataset = "bottleneck") => request<any>(`/api/research/datasets?dataset=${dataset}`),
  uploadDatasetCSV: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<any>("/api/research/datasets/upload", { method: "POST", body: fd });
  },

  askInvestigator: (question: string) =>
    request<any>("/api/investigator/ask", { method: "POST", body: JSON.stringify({ question }) }),
  getIncidents: () => request<any>("/api/incidents"),
  getSettings: () => request<any>("/api/settings"),
  updateSettings: (payload: any) =>
    request<any>("/api/settings", { method: "PUT", body: JSON.stringify(payload) }),
  purgeHistoryData: () => request<any>("/api/settings/data", { method: "DELETE" }),
};
