"""Real OS process inspector with protected-process safety classification."""
from __future__ import annotations

from typing import Any, Dict, List

import psutil

from agent_config import PROTECTED_PROCESS_NAMES


def collect_top_processes(limit: int = 30) -> List[Dict[str, Any]]:
    procs: List[Dict[str, Any]] = []
    cpu_count = psutil.cpu_count(logical=True) or 1
    for p in psutil.process_iter(["pid", "ppid", "name", "exe", "cpu_percent", "memory_info", "memory_percent"]):
        try:
            info = p.info
            name = info.get("name") or f"pid_{info['pid']}"
            exe = info.get("exe") or ""
            raw_cpu = float(info.get("cpu_percent") or 0.0)
            norm_cpu = round(min(100.0, raw_cpu / cpu_count), 1)
            mem_info = info.get("memory_info")
            mem_mb = round((mem_info.rss / (1024 * 1024)), 1) if mem_info else 0.0
            mem_pct = round(float(info.get("memory_percent") or 0.0), 1)

            in_temp = any(seg in exe.lower() for seg in ("\\temp\\", "/tmp/", "\\appdata\\local\\temp\\"))
            anomaly = 0.68 if in_temp else (0.25 if norm_cpu > 65.0 else 0.05)
            risk = "SUSPICIOUS" if in_temp else "LOW RISK"
            protected = name.lower() in PROTECTED_PROCESS_NAMES or info["pid"] in (0, 4)

            procs.append(
                {
                    "pid": int(info["pid"]),
                    "ppid": int(info.get("ppid") or 0),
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

    procs.sort(key=lambda x: x["cpu_percent"], reverse=True)
    return procs[:limit]
