from datetime import UTC, datetime, timedelta
import base64
import hashlib
import hmac
import secrets
from typing import Any
import uuid

from fastapi import Request
import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

from app.core.config import Settings, get_settings

password_hasher = PasswordHash((Argon2Hasher(),))

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128


class TokenValidationError(Exception):
    """Raised when a JWT access token is invalid, expired, or malformed."""


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return password_hasher.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored Argon2id hash."""
    if not plain_password or not password_hash:
        return False
    if len(plain_password.encode("utf-8")) > MAX_PASSWORD_LENGTH * 4:
        return False
    return password_hasher.verify(plain_password, password_hash)


def validate_password_strength(password: str) -> str:
    """Validate password length and character complexity."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.")
    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError(f"Password must not exceed {MAX_PASSWORD_LENGTH} characters.")
    if not any(c.islower() for c in password):
        raise ValueError("Password must include at least one lowercase letter.")
    if not any(c.isupper() for c in password):
        raise ValueError("Password must include at least one uppercase letter.")
    if not any(c.isdigit() for c in password):
        raise ValueError("Password must include at least one number.")
    return password


def normalize_email(email: str) -> str:
    """Normalize an email address by stripping whitespace and lowercasing."""
    return email.strip().lower()


def generate_opaque_token(nbytes: int = 48) -> str:
    """Generate a cryptographically secure URL-safe opaque token."""
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    """Compute a SHA-256 hex digest of an opaque token for database storage."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def constant_time_compare(a: str, b: str) -> bool:
    """Compare two strings in constant time."""
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def create_access_token(
    user_id: uuid.UUID | str,
    session_id: uuid.UUID | str,
    settings: Settings | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token and return (token, expires_in_seconds)."""
    cfg = settings or get_settings()
    now = datetime.now(UTC)
    expires_delta = timedelta(minutes=cfg.ACCESS_TOKEN_EXPIRE_MINUTES)
    exp = now + expires_delta

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "sid": str(session_id),
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "jti": str(uuid.uuid4()),
        "iss": cfg.JWT_ISSUER,
        "aud": cfg.JWT_AUDIENCE,
        "type": "access",
    }
    token = jwt.encode(payload, cfg.JWT_SECRET_KEY, algorithm=cfg.JWT_ALGORITHM)
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str, settings: Settings | None = None) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    cfg = settings or get_settings()
    try:
        payload = jwt.decode(
            token,
            cfg.JWT_SECRET_KEY,
            algorithms=[cfg.JWT_ALGORITHM],
            issuer=cfg.JWT_ISSUER,
            audience=cfg.JWT_AUDIENCE,
            options={"require": ["sub", "sid", "iat", "exp", "jti", "iss", "aud", "type"]},
        )
    except jwt.PyJWTError as exc:
        raise TokenValidationError("Invalid or expired access token.") from exc

    if payload.get("type") != "access":
        raise TokenValidationError("Invalid token type.")

    return payload


def generate_pkce_pair() -> tuple[str, str]:
    """Generate a PKCE (code_verifier, code_challenge) pair using S256."""
    code_verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    code_challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return code_verifier, code_challenge


def get_client_ip(request: Request, trusted_proxies: set[str] | None = None) -> str:
    """Extract client IP, trusting forwarding headers only from configured proxies."""
    direct_ip = request.client.host if request.client else "unknown"
    proxies = trusted_proxies if trusted_proxies is not None else get_settings().trusted_proxy_list

    if direct_ip in proxies:
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            first_hop = forwarded_for.split(",")[0].strip()
            if first_hop:
                return first_hop
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()

    return direct_ip


def get_user_agent(request: Request) -> str | None:
    """Extract truncated User-Agent header from the request."""
    ua = request.headers.get("user-agent")
    if not ua:
        return None
    return ua[:512]
