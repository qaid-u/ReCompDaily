"""Time-based one-time codes (RFC 6238), as Google Authenticator makes them.

SHA-1, 6 digits and 30-second steps are the app's defaults for a typed setup key.
"""

import base64
import hashlib
import hmac
import secrets
from datetime import datetime

PERIOD_SECONDS = 30
DIGITS = 6
# Steps accepted either side of the current one, for clock differences and slow typing.
DRIFT_STEPS = 1
SECRET_BYTES = 20


def new_secret() -> str:
    return base64.b32encode(secrets.token_bytes(SECRET_BYTES)).decode()


def decode_secret(text: str) -> bytes | None:
    """The key, or None if the text is not base32 or the key is too short to be safe."""
    cleaned = text.replace(" ", "").upper().rstrip("=")
    try:
        key = base64.b32decode(cleaned + "=" * (-len(cleaned) % 8))
    except ValueError:
        return None
    return key if len(key) >= SECRET_BYTES else None


def step_at(moment: datetime) -> int:
    return int(moment.timestamp()) // PERIOD_SECONDS


def code_for(key: bytes, step: int, digits: int = DIGITS) -> str:
    digest = hmac.new(key, step.to_bytes(8, "big"), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    number = int.from_bytes(digest[offset : offset + 4], "big") & 0x7FFFFFFF
    return str(number % 10**digits).zfill(digits)


def matching_step(key: bytes, code: str, now: datetime, last_used: int | None) -> int | None:
    """The step this code belongs to, if it is near `now` and newer than `last_used`."""
    current = step_at(now)
    for step in range(current - DRIFT_STEPS, current + DRIFT_STEPS + 1):
        if last_used is not None and step <= last_used:
            continue
        if hmac.compare_digest(code_for(key, step).encode(), code.encode()):
            return step
    return None
