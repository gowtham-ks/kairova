import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

from app.core.config import settings


def _hash(password: str, salt: str) -> str:
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt),
                          n=2**14, r=8, p=1).hex()


def load() -> dict | None:
    path = Path(settings.AUTH_FILE)
    return json.loads(path.read_text()) if path.exists() else None


def _save(data: dict) -> None:
    fd = os.open(settings.AUTH_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(data, f)


def set_password(password: str) -> None:
    if len(password) < 10:
        raise ValueError("Password must be at least 10 characters")
    salt = secrets.token_hex(16)
    _save({"salt": salt, "hash": _hash(password, salt), "secret": secrets.token_hex(32)})


def check_password(password: str, data: dict) -> bool:
    return hmac.compare_digest(_hash(password, data["salt"]), data["hash"])


def _sign(expires: str, secret: str) -> str:
    return hmac.new(secret.encode(), expires.encode(), hashlib.sha256).hexdigest()


def issue(secret: str, lifetime: int) -> str:
    expires = str(int(time.time()) + lifetime)
    return f"{expires}.{_sign(expires, secret)}"


def valid(token: str, secret: str) -> bool:
    expires, _, signature = token.partition(".")
    if not hmac.compare_digest(signature.encode(), _sign(expires, secret).encode()):
        return False
    return int(expires) > time.time()


def revoke_all() -> None:
    _save({**load(), "secret": secrets.token_hex(32)})
