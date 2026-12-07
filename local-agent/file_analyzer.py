"""Static local file analyzer (SHA-256 + Shannon Entropy)."""
from __future__ import annotations

import hashlib
import math
from collections import Counter
from pathlib import Path
from typing import Any, Dict


def shannon_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = Counter(data)
    n = len(data)
    return round(-sum((c / n) * math.log2(c / n) for c in counts.values()), 4)


def inspect_file_static(file_path: str) -> Dict[str, Any]:
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
    raw = path.read_bytes()
    return {
        "name": path.name,
        "path": str(path.resolve()),
        "size_bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "shannon_entropy": shannon_entropy(raw[:524288]),
        "is_pe_header": raw[:2] == b"MZ",
    }
