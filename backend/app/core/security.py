from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timezone
from typing import Optional

from fastapi import Header, HTTPException, status

from backend.app.core.config import settings


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def generate_token(prefix: str = "isys") -> str:
    return f"{prefix}_{secrets.token_urlsafe(24)}"


def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt_val = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_val.encode("utf-8"), 100_000).hex()
    return f"{salt_val}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    if "$" not in stored_hash:
        return False
    salt_val, expected = stored_hash.split("$", 1)
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_val.encode("utf-8"), 100_000).hex()
    return hmac.compare_digest(candidate, expected)


def verify_agent_token(x_agent_token: Optional[str] = Header(default=None)) -> str:
    if not x_agent_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-Agent-Token header for local agent authentication.",
        )
    if not hmac.compare_digest(x_agent_token, settings.AGENT_PAIRING_TOKEN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid local agent pairing token.",
        )
    return x_agent_token


def sanitize_filename(filename: str) -> str:
    """Prevent path traversal and unsafe characters on uploaded filenames."""
    base = filename.replace("\\", "/").split("/")[-1]
    cleaned = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in base)
    return cleaned[:120] or "uploaded_sample.bin"
