"""Authorized directory scanner with honest permission-denied reporting."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List

from file_analyzer import inspect_file_static


def scan_authorized_directory(directory: str, max_files: int = 150) -> Dict[str, Any]:
    root = Path(directory).resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Invalid directory: {directory}")

    scanned = 0
    perm_denied = 0
    high_entropy_items: List[Dict[str, Any]] = []

    for cur_root, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".venv", "node_modules", ".git")]
        for fname in files:
            if scanned >= max_files:
                break
            fpath = Path(cur_root) / fname
            try:
                info = inspect_file_static(str(fpath))
                scanned += 1
                if info["shannon_entropy"] >= 7.35:
                    high_entropy_items.append(info)
            except PermissionError:
                perm_denied += 1
            except OSError:
                continue
        if scanned >= max_files:
            break

    return {
        "directory": str(root),
        "files_scanned": scanned,
        "permission_denied": perm_denied,
        "high_entropy_candidates": high_entropy_items,
    }
