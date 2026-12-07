"""Combined host & telemetry snapshot builder."""
from __future__ import annotations

import platform
from typing import Any, Dict

import psutil

from agent_config import AGENT_UID
from hardware_monitor import collect_hardware_metrics
from process_monitor import collect_top_processes


def get_host_info() -> Dict[str, Any]:
    vm = psutil.virtual_memory()
    return {
        "agent_uid": AGENT_UID,
        "hostname": platform.node(),
        "os_name": platform.system(),
        "os_version": platform.version(),
        "architecture": platform.machine(),
        "cpu_model": platform.processor() or f"{platform.machine()} CPU",
        "cpu_cores": psutil.cpu_count(logical=True) or 1,
        "total_ram_gb": round(vm.total / (1024**3), 2),
    }


def build_telemetry_payload() -> Dict[str, Any]:
    host_info = get_host_info()
    metrics, sensor_availability = collect_hardware_metrics()
    processes = collect_top_processes(limit=30)
    if processes:
        top_cpu = max(p["cpu_percent"] for p in processes)
        metrics["top_proc_cpu_share"] = round(min(1.0, top_cpu / max(1.0, metrics["cpu_percent"])), 3)
        susp = sum(1 for p in processes if p["risk_level"] != "LOW RISK")
        metrics["unsigned_proc_ratio"] = round(susp / len(processes), 3)

    return {
        "agent_uid": AGENT_UID,
        "host_info": host_info,
        "metrics": metrics,
        "processes": processes,
        "sensor_availability": sensor_availability,
    }
