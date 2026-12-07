export interface ProcessItem {
  pid: number;
  ppid?: number;
  name: string;
  exe_path?: string;
  cpu_percent: number;
  memory_mb: number;
  memory_percent: number;
  disk_io_mbps?: number | null;
  net_kbps?: number | null;
  signature_status: string;
  anomaly_score: number;
  risk_level: string;
  protected?: boolean;
  priority?: string;
  shannon_entropy?: number;
  suspicious_reason?: string;
}

export interface TelemetryMetrics {
  cpu_percent: number;
  cpu_freq_ghz: number | null;
  cpu_base_ghz?: number | null;
  cpu_freq_ratio: number | null;
  per_core_percent?: number[];
  ram_percent: number;
  ram_total_gb: number;
  ram_used_gb: number;
  ram_available_gb: number;
  swap_percent: number;
  disk_percent: number;
  disk_total_gb?: number;
  disk_available_gb?: number;
  disk_read_mbps: number;
  disk_write_mbps: number;
  disk_latency_ms: number | null;
  cpu_temp_c: number | null;
  gpu_temp_c: number | null;
  gpu_percent: number | null;
  gpu_mem_used_gb?: number | null;
  gpu_mem_total_gb?: number | null;
  fan_rpm: number | null;
  thermal_throttling: boolean;
  temp_slope: number;
  net_down_mbps: number;
  net_up_mbps: number;
  active_connections?: number;
  process_count: number;
  top_proc_cpu_share: number;
  unsigned_proc_ratio: number;
  net_anomaly_score: number;
  active_security_findings?: number;
  health_score: number;
}

export interface TelemetryFrame {
  timestamp: string;
  data_origin: "LIVE" | "SIMULATION";
  scenario_name: string;
  agent_stale?: boolean;
  host_info: {
    hostname?: string;
    os_name?: string;
    cpu_model?: string;
    cpu_cores?: number;
    total_ram_gb?: number;
    gpu_name?: string;
  };
  metrics: TelemetryMetrics;
  health_breakdown?: {
    score: number;
    disclaimer: string;
    weights: Record<string, number>;
    penalties: Record<string, number>;
    thermal_sensor_handling: string;
  };
  sensor_availability: Record<string, { available: boolean; source: string }>;
  processes: ProcessItem[];
}

export interface HistoryPoint {
  time: string;
  cpu_percent: number;
  ram_percent: number;
  disk_percent: number;
  disk_latency_ms: number;
  cpu_temp_c: number | null;
  gpu_temp_c: number | null;
  net_down_mbps: number;
  net_up_mbps: number;
  health_score: number;
}

export interface ScenarioMeta {
  label: string;
  expected_bottleneck: string;
  description: string;
}

export interface ToastMessage {
  id: string;
  type: "success" | "error" | "info" | "warning";
  title: string;
  detail?: string;
}
