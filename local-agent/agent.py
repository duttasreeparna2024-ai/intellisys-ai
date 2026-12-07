"""IntelliSys AI Local System Agent — Authenticated Localhost Telemetry Bridge.

Usage:
    pip install -r requirements.txt
    python agent.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import psutil
import requests

# Ensure local-agent imports resolve whether run from root or local-agent/
sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent_config import AGENT_TOKEN, BACKEND_URL, POLL_INTERVAL_SECONDS
from telemetry import build_telemetry_payload, get_host_info


def register_with_backend() -> bool:
    host = get_host_info()
    headers = {"X-Agent-Token": AGENT_TOKEN}
    try:
        resp = requests.post(f"{BACKEND_URL}/api/agent/register", json=host, headers=headers, timeout=5)
        resp.raise_for_status()
        print(f"[IntelliSys Agent] Paired successfully with {BACKEND_URL} as {host['hostname']} ({host['os_name']})")
        return True
    except Exception as exc:
        print(f"[IntelliSys Agent] Pairing failed: {exc}")
        return False


def main() -> None:
    print(f"[IntelliSys Agent] Starting local telemetry bridge -> {BACKEND_URL}")
    # Prime psutil CPU measurement baseline
    psutil.cpu_percent(interval=None)
    for p in psutil.process_iter():
        try:
            p.cpu_percent(interval=None)
        except Exception:
            pass

    paired = False
    headers = {"X-Agent-Token": AGENT_TOKEN}

    while True:
        if not paired:
            paired = register_with_backend()
            if not paired:
                time.sleep(3.0)
                continue

        payload = build_telemetry_payload()
        try:
            resp = requests.post(
                f"{BACKEND_URL}/api/agent/telemetry",
                json=payload,
                headers=headers,
                timeout=4,
            )
            if resp.status_code == 200:
                data = resp.json()
                m = payload["metrics"]
                print(
                    f"[LIVE] CPU {m['cpu_percent']}% | RAM {m['ram_percent']}% | Temp {m['cpu_temp_c']}°C | Health {data.get('health_score')}/100"
                )
            else:
                print(f"[IntelliSys Agent] Telemetry rejected ({resp.status_code}): {resp.text}")
                paired = False
        except Exception as exc:
            print(f"[IntelliSys Agent] Connection lost: {exc}")
            paired = False

        time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
