"""Allowlisted non-destructive local optimization helpers."""
from __future__ import annotations

import tempfile
import time
from pathlib import Path
from typing import Any, Dict


ALLOWLISTED_ACTIONS = {
    "clear_stale_temp": "Remove unlocked temporary files older than 24 hours in user temp folder",
}


def clear_stale_user_temp(dry_run: bool = True) -> Dict[str, Any]:
    temp_dir = Path(tempfile.gettempdir())
    cutoff = time.time() - 86400
    candidates = 0
    reclaimed_bytes = 0
    removed = 0

    for entry in temp_dir.iterdir():
        try:
            if entry.is_file() and entry.stat().st_mtime < cutoff:
                size = entry.stat().st_size
                candidates += 1
                if not dry_run:
                    entry.unlink()
                    removed += 1
                reclaimed_bytes += size
        except (PermissionError, OSError):
            continue

    return {
        "action": "clear_stale_temp",
        "dry_run": dry_run,
        "candidates": candidates,
        "removed": removed,
        "reclaimed_mb": round(reclaimed_bytes / (1024 * 1024), 2),
    }
