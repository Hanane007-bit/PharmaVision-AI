"""Small, dependency-free authentication helpers for the local application."""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)
    return f"pbkdf2_sha256$600000${base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, rounds, salt, expected = stored.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), base64.b64decode(salt), int(rounds))
        return hmac.compare_digest(base64.b64encode(digest).decode(), expected)
    except (ValueError, TypeError):
        return False


def _secret() -> bytes:
    secret = os.getenv("AUTH_SECRET_KEY")
    if not secret:
        if os.getenv("APP_ENV", "development").lower() in {"production", "prod"}:
            raise RuntimeError("AUTH_SECRET_KEY must be configured in production")
        # Local development only. Production startup validates this setting.
        secret = "local-development-key-change-me"
    return secret.encode()


def create_token(user_id: int, session_version: int = 0) -> str:
    payload = base64.urlsafe_b64encode(json.dumps({"sub": user_id, "version": session_version, "exp": int(time.time()) + 86_400}).encode()).rstrip(b"=")
    signature = hmac.new(_secret(), payload, hashlib.sha256).digest()
    return f"{payload.decode()}.{base64.urlsafe_b64encode(signature).decode().rstrip('=')}"


def read_token(token: str) -> tuple[int, int] | None:
    try:
        payload_part, signature_part = token.split(".", 1)
        expected = hmac.new(_secret(), payload_part.encode(), hashlib.sha256).digest()
        signature = base64.urlsafe_b64decode(signature_part + "=" * (-len(signature_part) % 4))
        if not hmac.compare_digest(expected, signature):
            return None
        payload = json.loads(base64.urlsafe_b64decode(payload_part + "=" * (-len(payload_part) % 4)))
        return (int(payload["sub"]), int(payload.get("version", 0))) if payload["exp"] > time.time() else None
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        return None
