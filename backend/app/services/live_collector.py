"""Real-time 1Hz OS Hardware & Process Collector for Built-in Live Mode."""
from __future__ import annotations

import platform
import socket
import subprocess
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

import psutil

from backend.app.services.state_store import PROTECTED_PROCESSES


class RealTimeOSCollector:
    def __init__(self) -> None:
        self._prev_disk = psutil.disk_io_counters()
        self._prev_net = psutil.net_io_counters()
        self._prev_ts = time.perf_counter()
        self._proc_cache: Dict[int, psutil.Process] = {}
        self._cached_temp: Optional[float] = None
        self._cached_temp_avail: Dict[str, Any] = {
            "available": False,
            "source": "Probing OS thermal sensors...",
        }
        self._last_temp_probe: float = 0.0
        self.host_info = {
            "agent_uid": f"{socket.gethostname()}-{uuid.getnode():x}",
            "hostname": platform.node(),
            "os_name": platform.system(),
            "os_version": platform.version(),
            "architecture": platform.machine(),
            "cpu_model": platform.processor() or f"{platform.machine()} CPU",
            "cpu_cores": psutil.cpu_count(logical=True) or 1,
            "total_ram_gb": round(psutil.virtual_memory().total / (1024**3), 2),
            "gpu_name": "Host System GPU",
        }
        # Prime CPU baselines
        psutil.cpu_percent(interval=None)
        psutil.cpu_percent(interval=None, percpu=True)
        for p in psutil.process_iter(["pid"]):
            try:
                p.cpu_percent(interval=None)
                self._proc_cache[p.pid] = p
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

    def _probe_temperature(self) -> Tuple[Optional[float], Dict[str, Any]]:
        now = time.time()
        if (now - self._last_temp_probe) < 5.0:
            return self._cached_temp, self._cached_temp_avail
        self._last_temp_probe = now

        if hasattr(psutil, "sensors_temperatures"):
            try:
                temps = psutil.sensors_temperatures()
                if temps:
                    for key in ("coretemp", "k10temp", "cpu_thermal", "acpitz"):
                        if key in temps and temps[key]:
                            self._cached_temp = round(float(temps[key][0].current), 2)
                            self._cached_temp_avail = {"available": True, "source": f"psutil({key})"}
                            return self._cached_temp, self._cached_temp_avail
                    first = next(iter(temps.values()))
                    if first:
                        self._cached_temp = round(float(first[0].current), 2)
                        self._cached_temp_avail = {"available": True, "source": "psutil.sensors_temperatures"}
                        return self._cached_temp, self._cached_temp_avail
            except Exception:
                pass

        if platform.system() == "Windows":
            try:
                out = subprocess.check_output(
                    [
                        "powershell",
                        "-NoProfile",
                        "-Command",
                        "Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty CurrentTemperature",
                    ],
                    timeout=1.2,
                    stderr=subprocess.DEVNULL,
                    text=True,
                ).strip()
                if out.isdigit():
                    c = round((int(out) / 10.0) - 273.15, 2)
                    if 15.0 <= c <= 115.0:
                        self._cached_temp = c
                        self._cached_temp_avail = {"available": True, "source": "Windows WMI ACPI ThermalZone"}
                        return self._cached_temp, self._cached_temp_avail
            except Exception:
                pass

        self._cached_temp = None
        self._cached_temp_avail = {
            "available": False,
            "source": "OS sensor unexposed (requires OEM/admin thermal driver)",
        }
        return self._cached_temp, self._cached_temp_avail

    def _collect_processes(self, limit: int = 35) -> List[Dict[str, Any]]:
        procs: List[Dict[str, Any]] = []
        cpu_count = psutil.cpu_count(logical=True) or 1
        seen_pids = set()

        for p in psutil.process_iter(["pid", "ppid", "name", "exe", "memory_info", "memory_percent"]):
            try:
                pid = p.info["pid"]
                seen_pids.add(pid)
                cached = self._proc_cache.get(pid)
                if cached is None:
                    self._proc_cache[pid] = p
                    raw_cpu = float(p.cpu_percent(interval=None) or 0.0)
                else:
                    raw_cpu = float(cached.cpu_percent(interval=None) or 0.0)

                norm_cpu = round(min(100.0, raw_cpu / cpu_count), 1)
                name = p.info.get("name") or f"pid_{pid}"
                exe = p.info.get("exe") or ""
                mem_info = p.info.get("memory_info")
                mem_mb = round((mem_info.rss / (1024 * 1024)), 1) if mem_info else 0.0
                mem_pct = round(float(p.info.get("memory_percent") or 0.0), 1)

                in_temp = any(seg in exe.lower() for seg in ("\\temp\\", "/tmp/", "\\appdata\\local\\temp\\"))
                anomaly = 0.68 if in_temp else (0.28 if norm_cpu > 65.0 else 0.04)
                risk = "SUSPICIOUS" if in_temp else "LOW RISK"
                protected = name.lower() in PROTECTED_PROCESSES or pid in (0, 4)

                procs.append(
                    {
                        "pid": int(pid),
                        "ppid": int(p.info.get("ppid") or 0),
                        "name": name,
                        "exe_path": exe or "Access Restricted / Kernel",
                        "cpu_percent": norm_cpu,
                        "memory_mb": mem_mb,
                        "memory_percent": mem_pct,
                        "disk_io_mbps": None,
                        "net_kbps": None,
                        "signature_status": "OS/Verified" if not in_temp else "UNVERIFIED (Temp Path)",
                        "anomaly_score": round(anomaly, 2),
                        "risk_level": risk,
                        "protected": protected,
                    }
                )
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        # Prune terminated PIDs from cache
        for old_pid in list(self._proc_cache.keys()):
            if old_pid not in seen_pids:
                del self._proc_cache[old_pid]

        procs.sort(key=lambda x: (x["cpu_percent"], x["memory_mb"]), reverse=True)
        return procs[:limit]

    def collect_frame(self) -> Dict[str, Any]:
        now = time.perf_counter()
        dt = max(0.2, now - self._prev_ts)

        cpu_pct = float(psutil.cpu_percent(interval=None))
        per_core = [round(float(x), 1) for x in psutil.cpu_percent(interval=None, percpu=True)][:16]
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
        if cur_disk and self._prev_disk:
            disk_read_mbps = round(max(0.0, (cur_disk.read_bytes - self._prev_disk.read_bytes) / (1024 * 1024) / dt), 2)
            disk_write_mbps = round(max(0.0, (cur_disk.write_bytes - self._prev_disk.write_bytes) / (1024 * 1024) / dt), 2)
        self._prev_disk = cur_disk

        cur_net = psutil.net_io_counters()
        net_down_mbps = 0.0
        net_up_mbps = 0.0
        if cur_net and self._prev_net:
            net_down_mbps = round(max(0.0, (cur_net.bytes_recv - self._prev_net.bytes_recv) * 8 / 1_000_000 / dt), 2)
            net_up_mbps = round(max(0.0, (cur_net.bytes_sent - self._prev_net.bytes_sent) * 8 / 1_000_000 / dt), 2)
        self._prev_net = cur_net
        self._prev_ts = now

        cpu_temp, temp_avail = self._probe_temperature()
        processes = self._collect_processes(limit=35)
        proc_count = len(psutil.pids())

        top_share = 0.15
        unsigned_ratio = 0.0
        if processes:
            top_cpu = max(p["cpu_percent"] for p in processes)
            top_share = round(min(1.0, top_cpu / max(1.0, cpu_pct)), 3)
            susp = sum(1 for p in processes if p["risk_level"] != "LOW RISK")
            unsigned_ratio = round(susp / len(processes), 3)

        metrics = {
            "cpu_percent": round(cpu_pct, 2),
            "cpu_freq_ghz": freq_ghz,
            "cpu_base_ghz": base_ghz,
            "cpu_freq_ratio": freq_ratio,
            "per_core_percent": per_core,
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
            "disk_latency_ms": None,
            "cpu_temp_c": cpu_temp,
            "gpu_temp_c": None,
            "gpu_percent": None,
            "fan_rpm": None,
            "thermal_throttling": bool(cpu_temp is not None and cpu_temp >= 91.0),
            "temp_slope": 0.0,
            "net_down_mbps": net_down_mbps,
            "net_up_mbps": net_up_mbps,
            "active_connections": 0,
            "process_count": proc_count,
            "top_proc_cpu_share": top_share,
            "unsigned_proc_ratio": unsigned_ratio,
            "net_anomaly_score": 0.0,
            "active_security_findings": sum(1 for p in processes if p["risk_level"] != "LOW RISK"),
        }

        sensor_availability = {
            "cpu_temp": temp_avail,
            "gpu_temp": {"available": False, "source": "Requires vendor NVML/ADL binding"},
            "fan_rpm": {"available": False, "source": "Requires EC/motherboard sensor driver"},
            "disk_latency": {"available": False, "source": "Throughput via psutil; per-IO latency unexposed"},
        }

        return {
            "agent_uid": self.host_info["agent_uid"],
            "host_info": self.host_info,
            "metrics": metrics,
            "processes": processes,
            "sensor_availability": sensor_availability,
        }


live_collector = RealTimeOSCollector()
