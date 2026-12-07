"""Thread-safe runtime state & physics-coupled deterministic simulation engine."""
from __future__ import annotations

import threading
import time
from collections import deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List, Optional

import numpy as np


SCENARIO_CATALOG: Dict[str, Dict[str, Any]] = {
    "normal_workload": {
        "label": "Normal Computer Workload",
        "expected_bottleneck": "normal",
        "description": "Balanced desktop & browser workload with healthy thermal headroom.",
    },
    "cpu_saturation": {
        "label": "CPU Resource Saturation",
        "expected_bottleneck": "cpu_bottleneck",
        "description": "Sustained multi-core compute contention (video encode / compiler loop).",
    },
    "ram_pressure": {
        "label": "RAM Memory Pressure",
        "expected_bottleneck": "ram_pressure",
        "description": "Browser & IDE memory leak driving commit charge >92% and pagefile swap.",
    },
    "disk_io_contention": {
        "label": "Disk I/O Contention",
        "expected_bottleneck": "disk_io_bottleneck",
        "description": "Heavy random write/read queue saturation inflating storage latency >28 ms.",
    },
    "thermal_anomaly": {
        "label": "Thermal Throttling Anomaly",
        "expected_bottleneck": "thermal_limitation",
        "description": "Sustained 95°C+ CPU package heat triggering clock speed throttling.",
    },
    "excessive_background": {
        "label": "Excessive Background Processes",
        "expected_bottleneck": "excessive_background",
        "description": "260+ background daemons and updaters fragmenting CPU scheduling.",
    },
    "simulated_cryptominer": {
        "label": "Simulated Cryptominer Behaviour",
        "expected_bottleneck": "suspicious_process",
        "description": "Unsigned binary from Temp directory pinning CPU & outbound stratum socket.",
    },
    "simulated_ransomware": {
        "label": "Simulated Ransomware Activity",
        "expected_bottleneck": "suspicious_process",
        "description": "High-entropy file writer anomaly with rapid disk bursts (safe simulation).",
    },
    "multiple_bottlenecks": {
        "label": "Multiple Simultaneous Bottlenecks",
        "expected_bottleneck": "multiple_bottlenecks",
        "description": "Combined CPU saturation, RAM paging, disk queue, and thermal throttling.",
    },
    "unknown_anomaly": {
        "label": "Previously Unseen System Anomaly",
        "expected_bottleneck": "multiple_bottlenecks",
        "description": "Unusual cross-subsystem spike pattern outside standard baseline distributions.",
    },
}


PROTECTED_PROCESSES = {
    "system",
    "system idle process",
    "registry",
    "smss.exe",
    "csrss.exe",
    "wininit.exe",
    "services.exe",
    "lsass.exe",
    "svchost.exe",
    "winlogon.exe",
    "dwm.exe",
    "init",
    "systemd",
    "kernel_task",
}


def compute_health_score(metrics: Dict[str, Any]) -> Dict[str, Any]:
    """Documented weighted diagnostic indicator (0-100). Unavailable sensors are NOT treated as healthy."""
    cpu = float(metrics.get("cpu_percent", 0.0))
    ram = float(metrics.get("ram_percent", 0.0))
    disk = float(metrics.get("disk_percent", 0.0))
    latency = float(metrics.get("disk_latency_ms") or 2.0)
    temp = metrics.get("cpu_temp_c")
    net_anom = float(metrics.get("net_anomaly_score", 0.0))
    unsigned_ratio = float(metrics.get("unsigned_proc_ratio", 0.0))
    security_findings = int(metrics.get("active_security_findings", 0))

    cpu_penalty = max(0.0, (cpu - 35.0) / 65.0) * 20.0
    ram_penalty = max(0.0, (ram - 45.0) / 55.0) * 20.0
    storage_penalty = min(15.0, (max(0.0, disk - 40.0) / 60.0) * 9.0 + min(1.0, latency / 40.0) * 6.0)

    if temp is not None:
        thermal_penalty = max(0.0, (float(temp) - 55.0) / 45.0) * 20.0
        thermal_note = "Measured"
    else:
        # Unavailable thermal sensor: assign conservative neutral penalty (6/20) and flag availability
        thermal_penalty = 6.0
        thermal_note = "Unavailable (neutral uncertainty penalty applied)"

    proc_anom_penalty = min(10.0, unsigned_ratio * 28.0 + max(0.0, (metrics.get("process_count", 110) - 160) / 140.0) * 5.0)
    sec_penalty = min(15.0, security_findings * 4.5 + net_anom * 9.0)

    score = round(float(np.clip(100.0 - (cpu_penalty + ram_penalty + storage_penalty + thermal_penalty + proc_anom_penalty + sec_penalty), 5.0, 100.0)), 1)

    return {
        "score": score,
        "disclaimer": "Application-defined diagnostic indicator (not a certified hardware reliability metric).",
        "weights": {
            "cpu_pressure": 0.20,
            "memory_pressure": 0.20,
            "storage_pressure": 0.15,
            "thermal_condition": 0.20,
            "process_anomalies": 0.10,
            "security_findings": 0.15,
        },
        "penalties": {
            "cpu": round(cpu_penalty, 2),
            "memory": round(ram_penalty, 2),
            "storage": round(storage_penalty, 2),
            "thermal": round(thermal_penalty, 2),
            "process_anomaly": round(proc_anom_penalty, 2),
            "security": round(sec_penalty, 2),
        },
        "thermal_sensor_handling": thermal_note,
    }


class RuntimeStateStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.mode: str = "LIVE"  # LIVE (real-time host telemetry) | SIMULATION (fault lab)
        self.scenario: str = "normal_workload"
        self.intensity: float = 1.0
        self.seed: int = 42
        self.tick_counter: int = 0
        self.sim_temp_c: float = 49.5
        self.remediation_boost: Dict[str, float] = {
            "cpu_reduction": 0.0,
            "ram_reduction": 0.0,
            "disk_reduction": 0.0,
            "temp_reduction": 0.0,
            "security_cleared": 0.0,
        }

        self.history_sim: Deque[Dict[str, Any]] = deque(maxlen=1800)
        self.history_live: Deque[Dict[str, Any]] = deque(maxlen=1800)
        self.incidents: Deque[Dict[str, Any]] = deque(maxlen=200)

        self.live_agent_info: Optional[Dict[str, Any]] = None
        self.live_latest: Optional[Dict[str, Any]] = None
        self.live_processes: List[Dict[str, Any]] = []
        self.live_last_seen: float = 0.0

        self.quarantined_sim_items: set[str] = set()
        self.terminated_sim_pids: set[int] = set()
        self.lowered_priority_pids: set[int] = set()

        self.settings_state: Dict[str, Any] = {
            "telemetry_interval_seconds": 1.0,
            "data_retention_days": 30,
            "scan_exclusions": ["C:\\Windows\\WinSxS", "/proc", "/sys"],
            "preferred_thermal_model": "xgboost",
            "notifications_enabled": True,
        }

        # Seed initial 60 simulation frames so charts have rich history immediately on boot
        for _ in range(60):
            self.step_simulation()

    def set_mode(self, mode: str) -> None:
        with self._lock:
            self.mode = mode
            self.add_incident(
                category="system",
                severity="info",
                title=f"Switched runtime telemetry mode to {mode}",
                details={"mode": mode},
                data_origin=mode,
            )

    def configure_simulation(self, scenario: str, intensity: float = 1.0, seed: int = 42) -> None:
        with self._lock:
            if scenario not in SCENARIO_CATALOG:
                scenario = "normal_workload"
            self.mode = "SIMULATION"
            self.scenario = scenario
            self.intensity = intensity
            self.seed = seed
            self.remediation_boost = {
                "cpu_reduction": 0.0,
                "ram_reduction": 0.0,
                "disk_reduction": 0.0,
                "temp_reduction": 0.0,
                "security_cleared": 0.0,
            }
            self.terminated_sim_pids.clear()
            self.quarantined_sim_items.clear()
            self.add_incident(
                category="simulation",
                severity="warning" if scenario != "normal_workload" else "info",
                title=f"Simulation scenario activated: {SCENARIO_CATALOG[scenario]['label']}",
                details={"scenario": scenario, "intensity": intensity, "seed": seed},
                data_origin="SIMULATION",
            )

    def reset_simulation(self) -> None:
        self.configure_simulation("normal_workload", 1.0, 42)

    def apply_simulated_remediation(self, action_key: str) -> Dict[str, Any]:
        with self._lock:
            if action_key in ("clear_temp", "purge_standby_ram", "kill_ram_leaker"):
                self.remediation_boost["ram_reduction"] = min(42.0, self.remediation_boost["ram_reduction"] + 26.0)
                self.remediation_boost["disk_reduction"] = min(40.0, self.remediation_boost["disk_reduction"] + 12.0)
            if action_key in ("throttle_background", "disable_startup", "apply_power_profile"):
                self.remediation_boost["cpu_reduction"] = min(48.0, self.remediation_boost["cpu_reduction"] + 28.0)
                self.remediation_boost["temp_reduction"] = min(24.0, self.remediation_boost["temp_reduction"] + 14.0)
            if action_key in ("flush_disk_queue", "trim_storage"):
                self.remediation_boost["disk_reduction"] = min(55.0, self.remediation_boost["disk_reduction"] + 35.0)
            if action_key in ("isolate_suspicious", "quarantine_miner"):
                self.remediation_boost["security_cleared"] = 1.0
                self.remediation_boost["cpu_reduction"] = min(48.0, self.remediation_boost["cpu_reduction"] + 24.0)
                self.remediation_boost["temp_reduction"] = min(24.0, self.remediation_boost["temp_reduction"] + 11.0)
            # Advance 3 ticks so new metrics reflect remediation
            for _ in range(3):
                self.step_simulation()
            return self.get_current_telemetry("SIMULATION")

    def add_incident(
        self,
        category: str,
        severity: str,
        title: str,
        details: Optional[Dict[str, Any]] = None,
        data_origin: Optional[str] = None,
    ) -> None:
        with self._lock:
            self.incidents.appendleft(
                {
                    "id": f"inc-{int(time.time() * 1000)}-{len(self.incidents)}",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "category": category,
                    "severity": severity,
                    "title": title,
                    "data_origin": data_origin or self.mode,
                    "details": details or {},
                }
            )

    def ingest_live_telemetry(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            self.live_last_seen = time.time()
            self.live_agent_info = payload.get("host_info") or self.live_agent_info
            metrics = dict(payload.get("metrics") or {})
            processes = list(payload.get("processes") or [])
            sensor_avail = dict(payload.get("sensor_availability") or {})

            health_info = compute_health_score(metrics)
            frame = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data_origin": "LIVE",
                "scenario_name": "live_hardware",
                "host_info": self.live_agent_info or {},
                "metrics": {**metrics, "health_score": health_info["score"]},
                "health_breakdown": health_info,
                "sensor_availability": sensor_avail,
                "processes": processes,
            }
            self.live_latest = frame
            self.live_processes = processes
            self.history_live.append(frame)

            if metrics.get("cpu_temp_c") and float(metrics["cpu_temp_c"]) > 88.0:
                self.add_incident(
                    "thermal",
                    "critical",
                    f"Live CPU thermal threshold exceeded ({metrics['cpu_temp_c']}°C)",
                    {"cpu_temp_c": metrics["cpu_temp_c"]},
                    "LIVE",
                )
            return frame

    def is_live_agent_connected(self) -> bool:
        with self._lock:
            return (time.time() - self.live_last_seen) < 12.0 and self.live_latest is not None

    def step_simulation(self) -> Dict[str, Any]:
        with self._lock:
            self.tick_counter += 1
            t = self.tick_counter
            rng = np.random.default_rng(self.seed + t)
            k = self.intensity
            sc = self.scenario

            # Base normal workload
            cpu = 24.0 + 7.5 * np.sin(t / 7.0) + rng.normal(0, 2.2)
            freq_ghz = 3.65 + rng.normal(0, 0.08)
            base_ghz = 3.40
            ram = 41.0 + 3.0 * np.sin(t / 13.0) + rng.normal(0, 1.0)
            swap = 8.0 + rng.normal(0, 0.8)
            disk = 14.0 + 4.5 * np.cos(t / 6.0) + rng.normal(0, 1.8)
            disk_read = 18.0 + abs(rng.normal(0, 6.0))
            disk_write = 12.0 + abs(rng.normal(0, 4.0))
            latency = 1.9 + abs(rng.normal(0, 0.5))
            gpu = 16.0 + 4.0 * np.sin(t / 9.0) + rng.normal(0, 1.5)
            procs = 118 + int(rng.integers(-3, 4))
            top_share = 0.14
            unsigned_ratio = 0.02
            net_anom = 0.04
            net_down = 8.5 + abs(rng.normal(0, 2.4))
            net_up = 2.1 + abs(rng.normal(0, 0.7))
            fan_rpm = 1850

            if sc == "cpu_saturation":
                cpu = 84.0 + 8.0 * k + rng.normal(0, 2.5)
                freq_ghz = 4.15
                gpu = 28.0 + rng.normal(0, 2.0)
                top_share = 0.56
                fan_rpm = 3850
            elif sc == "ram_pressure":
                ram = 84.0 + 9.0 * k + rng.normal(0, 1.2)
                swap = 56.0 + 18.0 * k + rng.normal(0, 2.5)
                disk = 48.0 + 10.0 * k + rng.normal(0, 3.0)
                latency = 11.4 + 4.0 * k
                top_share = 0.34
            elif sc == "disk_io_contention":
                disk = 88.0 + 9.0 * k + rng.normal(0, 2.0)
                disk_read = 165.0 * k + rng.normal(0, 14.0)
                disk_write = 240.0 * k + rng.normal(0, 18.0)
                latency = 29.0 * k + rng.normal(0, 2.8)
                cpu = 44.0 + rng.normal(0, 3.0)
            elif sc == "thermal_anomaly":
                cpu = 74.0 + 8.0 * k + rng.normal(0, 2.0)
                freq_ghz = max(1.45, 2.25 - 0.35 * k)  # Thermal throttling clock drop
                fan_rpm = 4650
                top_share = 0.39
            elif sc == "excessive_background":
                procs = int(245 + 45 * k)
                cpu = 66.0 + 8.0 * k + rng.normal(0, 3.0)
                ram = 72.0 + 7.0 * k + rng.normal(0, 1.8)
                top_share = 0.09
                unsigned_ratio = 0.08
            elif sc == "simulated_cryptominer":
                if self.remediation_boost["security_cleared"] < 0.5 and 4820 not in self.terminated_sim_pids:
                    cpu = 83.0 + 9.0 * k + rng.normal(0, 2.0)
                    gpu = 76.0 + 10.0 * k
                    top_share = 0.72
                    unsigned_ratio = 0.22
                    net_anom = 0.86
                    net_up = 14.5 * k
                    fan_rpm = 4300
            elif sc == "simulated_ransomware":
                if self.remediation_boost["security_cleared"] < 0.5 and 5192 not in self.terminated_sim_pids:
                    disk = 91.0 + 6.0 * k
                    disk_write = 310.0 * k
                    latency = 36.0 * k
                    cpu = 68.0 + 6.0 * k
                    top_share = 0.48
                    unsigned_ratio = 0.25
                    net_anom = 0.68
            elif sc == "multiple_bottlenecks":
                cpu = 86.0 + 7.0 * k + rng.normal(0, 2.0)
                ram = 87.0 + 7.0 * k + rng.normal(0, 1.5)
                swap = 64.0 + 15.0 * k
                disk = 82.0 + 10.0 * k
                latency = 24.0 * k
                freq_ghz = 1.85
                fan_rpm = 4700
            elif sc == "unknown_anomaly":
                cpu = 71.0 + 14.0 * np.sin(t / 2.2)
                ram = 78.0 + 8.0 * np.cos(t / 3.0)
                net_anom = 0.78
                unsigned_ratio = 0.19
                latency = 19.5 * k

            # Apply safe simulation remediations if user executed optimization/fix
            cpu = float(np.clip(cpu - self.remediation_boost["cpu_reduction"], 8.0, 99.5))
            ram = float(np.clip(ram - self.remediation_boost["ram_reduction"], 18.0, 99.2))
            disk = float(np.clip(disk - self.remediation_boost["disk_reduction"], 3.0, 100.0))
            latency = float(np.clip(latency * (1.0 - min(0.75, self.remediation_boost["disk_reduction"] / 65.0)), 0.6, 95.0))
            if self.remediation_boost["security_cleared"] > 0.5:
                net_anom = 0.04
                unsigned_ratio = 0.02

            # First-order thermal dynamics
            target_temp = 30.0 + 0.48 * cpu + 0.18 * gpu + (17.0 if sc == "thermal_anomaly" else 0.0) - self.remediation_boost["temp_reduction"]
            if sc == "thermal_anomaly" and self.remediation_boost["temp_reduction"] < 5.0:
                target_temp = max(target_temp, 93.5 + 2.5 * k)
            self.sim_temp_c = float(np.clip(self.sim_temp_c + 0.18 * (target_temp - self.sim_temp_c) + rng.normal(0, 0.35), 34.0, 102.0))

            prev_temp = self.history_sim[-1]["metrics"]["cpu_temp_c"] if self.history_sim else self.sim_temp_c
            temp_slope = round((self.sim_temp_c - float(prev_temp)) * 6.0, 3)

            total_ram_gb = 16.0
            ram_used_gb = round((ram / 100.0) * total_ram_gb, 2)
            ram_avail_gb = round(total_ram_gb - ram_used_gb, 2)

            processes = self._build_sim_processes(sc, k, cpu, ram, disk_write)
            active_findings = 1 if (sc in ("simulated_cryptominer", "simulated_ransomware") and self.remediation_boost["security_cleared"] < 0.5) else 0

            metrics = {
                "cpu_percent": round(cpu, 2),
                "cpu_freq_ghz": round(freq_ghz, 2),
                "cpu_base_ghz": base_ghz,
                "cpu_freq_ratio": round(freq_ghz / base_ghz, 3),
                "per_core_percent": [round(float(np.clip(cpu + rng.normal(0, 5.5), 3, 100)), 1) for _ in range(8)],
                "ram_percent": round(ram, 2),
                "ram_total_gb": total_ram_gb,
                "ram_used_gb": ram_used_gb,
                "ram_available_gb": ram_avail_gb,
                "swap_percent": round(float(np.clip(swap, 0, 100)), 2),
                "disk_percent": round(disk, 2),
                "disk_total_gb": 512.0,
                "disk_available_gb": 198.4,
                "disk_read_mbps": round(float(np.clip(disk_read, 0.5, 650.0)), 2),
                "disk_write_mbps": round(float(np.clip(disk_write, 0.5, 650.0)), 2),
                "disk_latency_ms": round(latency, 2),
                "cpu_temp_c": round(self.sim_temp_c, 2),
                "gpu_temp_c": round(float(np.clip(self.sim_temp_c - 6.5 + 0.12 * gpu, 32, 95)), 2),
                "gpu_percent": round(float(np.clip(gpu, 1, 99)), 2),
                "gpu_mem_used_gb": round(float(np.clip(gpu / 20.0, 0.4, 7.6)), 2),
                "gpu_mem_total_gb": 8.0,
                "fan_rpm": int(fan_rpm + rng.integers(-40, 45)),
                "thermal_throttling": bool(self.sim_temp_c >= 91.0 or (freq_ghz < 2.3 and cpu > 60)),
                "temp_slope": temp_slope,
                "net_down_mbps": round(float(np.clip(net_down, 0.1, 400)), 2),
                "net_up_mbps": round(float(np.clip(net_up, 0.1, 200)), 2),
                "active_connections": 42 + (14 if net_anom > 0.5 else 0),
                "process_count": procs,
                "top_proc_cpu_share": round(top_share, 3),
                "unsigned_proc_ratio": round(unsigned_ratio, 3),
                "net_anomaly_score": round(net_anom, 3),
                "active_security_findings": active_findings,
            }
            health_info = compute_health_score(metrics)
            metrics["health_score"] = health_info["score"]

            frame = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data_origin": "SIMULATION",
                "scenario_name": sc,
                "host_info": {
                    "hostname": "SIM-WORKSTATION-X1",
                    "os_name": "Windows 11 Pro (Simulated Twin)",
                    "cpu_model": "Intel Core i7-13700H (12C / 16T)",
                    "cpu_cores": 12,
                    "total_ram_gb": 16.0,
                    "gpu_name": "NVIDIA RTX 4060 Laptop GPU (8GB)",
                },
                "metrics": metrics,
                "health_breakdown": health_info,
                "sensor_availability": {
                    "cpu_temp": {"available": True, "source": "Physics Thermal Twin"},
                    "gpu_temp": {"available": True, "source": "Physics Thermal Twin"},
                    "fan_rpm": {"available": True, "source": "Simulated EC Sensor"},
                    "disk_latency": {"available": True, "source": "Simulated Queue Model"},
                },
                "processes": processes,
            }
            self.history_sim.append(frame)
            return frame

    def _build_sim_processes(
        self, scenario: str, k: float, cpu: float, ram: float, disk_write: float
    ) -> List[Dict[str, Any]]:
        base = [
            {
                "pid": 4,
                "ppid": 0,
                "name": "System",
                "exe_path": "C:\\Windows\\System32\\ntoskrnl.exe",
                "cpu_percent": 1.2,
                "memory_mb": 148.0,
                "memory_percent": 0.9,
                "disk_io_mbps": 1.4,
                "net_kbps": 0.0,
                "signature_status": "VERIFIED (Microsoft)",
                "anomaly_score": 0.02,
                "risk_level": "LOW RISK",
                "protected": True,
            },
            {
                "pid": 1840,
                "ppid": 920,
                "name": "chrome.exe",
                "exe_path": "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
                "cpu_percent": round(18.5 * k if scenario == "ram_pressure" else 7.4, 1),
                "memory_mb": round(6840.0 * k if scenario in ("ram_pressure", "multiple_bottlenecks") else 1420.0, 1),
                "memory_percent": round(41.8 * k if scenario in ("ram_pressure", "multiple_bottlenecks") else 8.7, 1),
                "disk_io_mbps": 4.2,
                "net_kbps": 320.0,
                "signature_status": "VERIFIED (Google LLC)",
                "anomaly_score": 0.31 if scenario == "ram_pressure" else 0.08,
                "risk_level": "LOW RISK",
                "protected": False,
            },
            {
                "pid": 2412,
                "ppid": 1104,
                "name": "Code.exe",
                "exe_path": "C:\\Users\\koust\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe",
                "cpu_percent": round(24.0 * k if scenario == "cpu_saturation" else 5.2, 1),
                "memory_mb": 1180.0,
                "memory_percent": 7.2,
                "disk_io_mbps": 2.1,
                "net_kbps": 42.0,
                "signature_status": "VERIFIED (Microsoft)",
                "anomaly_score": 0.07,
                "risk_level": "LOW RISK",
                "protected": False,
            },
            {
                "pid": 3108,
                "ppid": 740,
                "name": "SearchIndexer.exe",
                "exe_path": "C:\\Windows\\System32\\SearchIndexer.exe",
                "cpu_percent": 9.4 if scenario == "disk_io_contention" else 1.4,
                "memory_mb": 340.0,
                "memory_percent": 2.1,
                "disk_io_mbps": round(disk_write * 0.72 if scenario == "disk_io_contention" else 2.6, 1),
                "net_kbps": 0.0,
                "signature_status": "VERIFIED (Microsoft)",
                "anomaly_score": 0.24 if scenario == "disk_io_contention" else 0.04,
                "risk_level": "LOW RISK",
                "protected": True,
            },
            {
                "pid": 3690,
                "ppid": 1104,
                "name": "ffmpeg_render.exe",
                "exe_path": "C:\\Program Files\\MediaSuite\\ffmpeg_render.exe",
                "cpu_percent": round(min(78.0, cpu * 0.62) if scenario in ("cpu_saturation", "thermal_anomaly", "multiple_bottlenecks") else 3.1, 1),
                "memory_mb": 980.0,
                "memory_percent": 6.0,
                "disk_io_mbps": 14.8,
                "net_kbps": 0.0,
                "signature_status": "VERIFIED (FFmpeg)",
                "anomaly_score": 0.14,
                "risk_level": "LOW RISK",
                "protected": False,
            },
        ]

        if scenario == "simulated_cryptominer" and self.remediation_boost["security_cleared"] < 0.5:
            base.append(
                {
                    "pid": 4820,
                    "ppid": 2910,
                    "name": "svchost_updater.exe",
                    "exe_path": "C:\\Users\\koust\\AppData\\Local\\Temp\\svchost_updater.exe",
                    "cpu_percent": round(min(88.0, cpu * 0.76), 1),
                    "memory_mb": 612.0,
                    "memory_percent": 3.8,
                    "disk_io_mbps": 1.2,
                    "net_kbps": 1840.0,
                    "signature_status": "UNSIGNED",
                    "anomaly_score": 0.94,
                    "risk_level": "HIGH RISK",
                    "protected": False,
                    "shannon_entropy": 7.89,
                    "suspicious_reason": "Unsigned executable in %TEMP%, masquerading name, outbound stratum-like socket on port 4444.",
                }
            )
        if scenario == "simulated_ransomware" and self.remediation_boost["security_cleared"] < 0.5:
            base.append(
                {
                    "pid": 5192,
                    "ppid": 3022,
                    "name": "doc_sync_helper.exe",
                    "exe_path": "C:\\Users\\koust\\AppData\\Roaming\\Cache\\doc_sync_helper.exe",
                    "cpu_percent": round(min(64.0, cpu * 0.58), 1),
                    "memory_mb": 420.0,
                    "memory_percent": 2.6,
                    "disk_io_mbps": round(disk_write * 0.82, 1),
                    "net_kbps": 610.0,
                    "signature_status": "UNSIGNED",
                    "anomaly_score": 0.96,
                    "risk_level": "HIGH RISK",
                    "protected": False,
                    "shannon_entropy": 7.94,
                    "suspicious_reason": "Rapid high-entropy sequential writes in Documents (simulated pattern; non-destructive).",
                }
            )

        filtered = [p for p in base if p["pid"] not in self.terminated_sim_pids]
        for p in filtered:
            if p["pid"] in self.lowered_priority_pids:
                p["cpu_percent"] = round(p["cpu_percent"] * 0.65, 1)
                p["priority"] = "BELOW_NORMAL"
            else:
                p["priority"] = "NORMAL"
        return sorted(filtered, key=lambda x: x["cpu_percent"], reverse=True)

    def get_current_telemetry(self, requested_origin: Optional[str] = None) -> Dict[str, Any]:
        with self._lock:
            target = requested_origin or self.mode
            if target == "LIVE" and self.is_live_agent_connected() and self.live_latest is not None:
                return self.live_latest
            if target == "LIVE" and not self.is_live_agent_connected():
                # Never silently mix simulated readings as LIVE: explicitly report disconnected status
                if self.live_latest is not None:
                    return {**self.live_latest, "agent_stale": True}
            if not self.history_sim:
                return self.step_simulation()
            return self.history_sim[-1]

    def get_history(self, origin: Optional[str] = None, limit: int = 120) -> List[Dict[str, Any]]:
        with self._lock:
            target = origin or self.mode
            buf = self.history_live if target == "LIVE" else self.history_sim
            items = list(buf)
            return items[-limit:]


state_store = RuntimeStateStore()
