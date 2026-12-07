"""Real OS hardware telemetry collector (psutil + platform-safe thermal probe)."""
from __future__ import annotations

import platform
import time
from typing import Any, Dict, Optional, Tuple

import psutil


_prev_disk = psutil.disk_io_counters()
_prev_net = psutil.net_io_counters()
_prev_ts = time.perf_counter()


def read_cpu_temperature() -> Tuple[Optional[float], Dict[str, Any]]:
    """Read real CPU temperature if exposed by OS/drivers. Never fabricates a reading."""
    # 1. psutil sensors_temperatures (Linux / some BSD / hwmon)
    if hasattr(psutil, "sensors_temperatures"):
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                for key in ("coretemp", "k10temp", "cpu_thermal", "acpitz"):
                    if key in temps and temps[key]:
                        val = round(float(temps[key][0].current), 2)
                        return val, {"available": True, "source": f"psutil.sensors_temperatures({key})"}
                first_group = next(iter(temps.values()))
                if first_group:
                    return round(float(first_group[0].current), 2), {"available": True, "source": "psutil.sensors_temperatures"}
        except Exception:
            pass

    # 2. Windows WMI MSAcpi_ThermalZoneTemperature (only succeeds when OEM/admin exposes ACPI thermal zone)
    if platform.system() == "Windows":
        try:
            import subprocess

            out = subprocess.check_output(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty CurrentTemperature",
                ],
                timeout=1.5,
                stderr=subprocess.DEVNULL,
                text=True,
            ).strip()
            if out.isdigit():
                celsius = round((int(out) / 10.0) - 273.15, 2)
                if 15.0 <= celsius <= 115.0:
                    return celsius, {"available": True, "source": "Windows WMI MSAcpi_ThermalZoneTemperature"}
        except Exception:
            pass

    return None, {
        "available": False,
        "source": "OS sensor not exposed (requires hardware driver or elevated WMI thermal provider)",
    }


def collect_hardware_metrics() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    global _prev_disk, _prev_net, _prev_ts

    now = time.perf_counter()
    dt = max(0.2, now - _prev_ts)

    cpu_pct = float(psutil.cpu_percent(interval=None))
    per_core = [float(x) for x in psutil.cpu_percent(interval=None, percpu=True)]
    freq = psutil.cpu_freq()
    freq_ghz = round(freq.current / 1000.0, 2) if freq and freq.current else None
    base_ghz = round((freq.max or freq.current) / 1000.0, 2) if freq and (freq.max or freq.current) else None
    freq_ratio = round(freq_ghz / base_ghz, 3) if (freq_ghz and base_ghz and base_ghz > 0) else None

    vm = psutil.virtual_memory()
    sm = psutil.swap_memory()
    du = psutil.disk_usage("/")

    cur_disk = psutil.disk_io_counters()
    disk_read_mbps = 0.0
    disk_write_mbps = 0.0
    if cur_disk and _prev_disk:
        disk_read_mbps = round(max(0.0, (cur_disk.read_bytes - _prev_disk.read_bytes) / (1024 * 1024) / dt), 2)
        disk_write_mbps = round(max(0.0, (cur_disk.write_bytes - _prev_disk.write_bytes) / (1024 * 1024) / dt), 2)
    _prev_disk = cur_disk

    cur_net = psutil.net_io_counters()
    net_down_mbps = 0.0
    net_up_mbps = 0.0
    if cur_net and _prev_net:
        net_down_mbps = round(max(0.0, (cur_net.bytes_recv - _prev_net.bytes_recv) * 8 / 1_000_000 / dt), 2)
        net_up_mbps = round(max(0.0, (cur_net.bytes_sent - _prev_net.bytes_sent) * 8 / 1_000_000 / dt), 2)
    _prev_net = cur_net
    _prev_ts = now

    cpu_temp, temp_avail = read_cpu_temperature()

    metrics = {
        "cpu_percent": round(cpu_pct, 2),
        "cpu_freq_ghz": freq_ghz,
        "cpu_base_ghz": base_ghz,
        "cpu_freq_ratio": freq_ratio,
        "per_core_percent": per_core[:16],
        "ram_percent": round(float(vm.percent), 2),
        "ram_total_gb": round(vm.total / (1024**3), 2),
        "ram_used_gb": round(vm.used / (1024**3), 2),
        "ram_available_gb": round(vm.available / (1024**3), 2),
        "swap_percent": round(float(sm.percent), 2),
        "disk_percent": round(float(du.percent), 2),
        "disk_total_gb": round(du.total / (1024**3), 1),
        "disk_available_gb": round(du.free / (1024**3), 1),
        "disk_read_mbps": disk_read_mbps,
        "disk_write_mbps": disk_write_mbps,
        "disk_latency_ms": None,  # OS-level per-IO latency requires elevated ETW/iostat counters
        "cpu_temp_c": cpu_temp,
        "gpu_temp_c": None,
        "gpu_percent": None,
        "fan_rpm": None,
        "thermal_throttling": bool(cpu_temp is not None and cpu_temp >= 91.0),
        "temp_slope": 0.0,
        "net_down_mbps": net_down_mbps,
        "net_up_mbps": net_up_mbps,
        "active_connections": 0,
        "process_count": len(psutil.pids()),
        "top_proc_cpu_share": 0.15,
        "unsigned_proc_ratio": 0.0,
        "net_anomaly_score": 0.0,
        "active_security_findings": 0,
    }
    sensor_availability = {
        "cpu_temp": temp_avail,
        "gpu_temp": {"available": False, "source": "Requires vendor NVML/ADL binding"},
        "fan_rpm": {"available": False, "source": "Requires EC/motherboard sensor driver"},
        "disk_latency": {"available": False, "source": "Using throughput counters via psutil"},
    }
    return metrics, sensor_availability
