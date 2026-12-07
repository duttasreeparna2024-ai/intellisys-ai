"""Configuration for the IntelliSys AI Local Agent (localhost-only, token-authenticated)."""
from __future__ import annotations

import os
import socket
import uuid


BACKEND_URL = os.getenv("INTELLISYS_BACKEND_URL", "http://127.0.0.1:8000")
AGENT_TOKEN = os.getenv("INTELLISYS_AGENT_TOKEN", "intellisys-local-dev-token-2026")
POLL_INTERVAL_SECONDS = float(os.getenv("INTELLISYS_POLL_INTERVAL", "1.5"))
AGENT_UID = os.getenv(
    "INTELLISYS_AGENT_UID",
    f"{socket.gethostname()}-{uuid.getnode():x}",
)

PROTECTED_PROCESS_NAMES = {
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
}
