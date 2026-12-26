"""Utility and security helper functions for AI Tutor."""

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple


PBKDF2_ITERATIONS = 120_000
SALT_BYTES = 16


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 with a random salt."""
    if not password:
        raise ValueError("Password cannot be empty.")
    salt = secrets.token_bytes(SALT_BYTES)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
    if not password or not stored_hash:
        return False
    try:
        algorithm, iter_str, salt_hex, hash_hex = stored_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
        candidate = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            iterations,
        )
        return hmac.compare_digest(candidate, expected)
    except (ValueError, TypeError):
        return False


def validate_username(username: str) -> Tuple[bool, str]:
    """Validate username format (3-30 chars, alphanumeric or underscore)."""
    cleaned = (username or "").strip()
    if len(cleaned) < 3 or len(cleaned) > 30:
        return False, "Username must be between 3 and 30 characters."
    if not re.match(r"^[a-zA-Z0-9_]+$", cleaned):
        return False, "Username may only contain letters, numbers, and underscores."
    return True, ""


def validate_email(email: str) -> Tuple[bool, str]:
    """Validate email address format."""
    cleaned = (email or "").strip()
    if not re.match(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$", cleaned):
        return False, "Please enter a valid email address."
    return True, ""


def validate_password(password: str) -> Tuple[bool, str]:
    """Validate minimum password complexity."""
    if not password or len(password) < 6:
        return False, "Password must be at least 6 characters long."
    if not any(ch.isalpha() for ch in password) or not any(ch.isdigit() for ch in password):
        return False, "Password must include at least one letter and one number."
    return True, ""


def generate_session_token() -> str:
    """Generate a cryptographically secure session token."""
    return secrets.token_urlsafe(32)


def get_expiry_timestamp(days: int = 7) -> str:
    """Return an ISO-formatted UTC expiry timestamp."""
    dt = datetime.now(timezone.utc) + timedelta(days=days)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    """Clamp a numeric value between low and high bounds."""
    return max(low, min(high, float(value)))


def format_duration(seconds: float) -> str:
    """Format elapsed seconds into human-readable mm:ss or Xm Ys."""
    sec = max(0, int(round(seconds)))
    mins, rem = divmod(sec, 60)
    if mins == 0:
        return f"{rem}s"
    return f"{mins}m {rem}s"


def difficulty_badge(difficulty: str) -> str:
    """Return a clean label + indicator for difficulty level."""
    mapping = {
        "beginner": "Beginner",
        "intermediate": "Intermediate",
        "advanced": "Advanced",
        "adaptive": "Adaptive",
    }
    return mapping.get((difficulty or "").lower(), str(difficulty).title())


def mastery_status_label(mastery_prob: float) -> str:
    """Map BKT mastery probability (0..1) to an academic status label."""
    if mastery_prob >= 0.85:
        return "Mastered"
    if mastery_prob >= 0.65:
        return "Proficient"
    if mastery_prob >= 0.45:
        return "Developing"
    return "Needs Foundation"


def safe_mean(values: list[float], default: float = 0.0) -> float:
    """Compute arithmetic mean safely for possibly empty lists."""
    if not values:
        return default
    return float(sum(values) / len(values))


def parse_timestamp(ts: Optional[str]) -> Optional[datetime]:
    """Parse SQLite timestamp string into datetime."""
    if not ts:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(ts[:19], fmt)
        except ValueError:
            continue
    return None
