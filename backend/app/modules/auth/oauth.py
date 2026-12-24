from dataclasses import dataclass
import json
import logging
from typing import Any
import uuid

from authlib.integrations.httpx_client import AsyncOAuth2Client
import httpx
import jwt
from redis.exceptions import RedisError

from app.core.config import get_settings
from app.core.security import (
    constant_time_compare,
    generate_opaque_token,
    generate_pkce_pair,
    hash_token,
)
from app.infrastructure.redis import get_redis_client

logger = logging.getLogger(__name__)

GOOGLE_AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = ("https://accounts.google.com", "accounts.google.com")


class GoogleOAuthError(Exception):
    """Raised when Google OAuth configuration, state, or token validation fails."""


@dataclass(frozen=True, slots=True)
class GoogleIdentity:
    """Verified identity claims extracted from a Google ID token."""

    sub: str
    email: str
    email_verified: bool
    full_name: str
    avatar_url: str | None


@dataclass(frozen=True, slots=True)
class OAuthTransaction:
    """Validated OAuth state payload retrieved from Redis."""

    nonce: str
    code_verifier: str
    mode: str
    user_id: uuid.UUID | None


async def create_google_authorization_request(
    *,
    mode: str = "login",
    user_id: uuid.UUID | None = None,
) -> tuple[str, str]:
    """Create a Google OIDC authorization URL with PKCE, state, nonce, and browser binding."""
    settings = get_settings()
    if not settings.google_oauth_enabled:
        raise GoogleOAuthError("Google OAuth is not configured.")

    state = generate_opaque_token(32)
    nonce = generate_opaque_token(32)
    bind_token = generate_opaque_token(32)
    code_verifier, code_challenge = generate_pkce_pair()

    payload = {
        "nonce": nonce,
        "code_verifier": code_verifier,
        "bind_hash": hash_token(bind_token),
        "mode": mode,
        "user_id": str(user_id) if user_id else None,
    }

    try:
        client = get_redis_client()
        await client.set(
            f"oauth:state:{state}",
            json.dumps(payload),
            ex=settings.OAUTH_STATE_TTL_SECONDS,
        )
    except RedisError as exc:
        logger.error("Redis unavailable storing OAuth state: %s", exc)
        raise GoogleOAuthError("Authentication state storage is temporarily unavailable.") from exc

    oauth_client = AsyncOAuth2Client(
        client_id=settings.GOOGLE_CLIENT_ID,
        redirect_uri=settings.GOOGLE_REDIRECT_URI,
        scope="openid email profile",
    )
    authorization_url, _ = oauth_client.create_authorization_url(
        GOOGLE_AUTHORIZE_URL,
        state=state,
        nonce=nonce,
        code_challenge=code_challenge,
        code_challenge_method="S256",
        access_type="online",
        prompt="select_account",
    )
    return authorization_url, bind_token


async def consume_oauth_state(state: str, bind_token: str | None) -> OAuthTransaction:
    """Atomically retrieve, validate, and consume a stored OAuth state from Redis."""
    if not state or not bind_token:
        raise GoogleOAuthError("Missing OAuth state or browser binding.")

    key = f"oauth:state:{state}"
    try:
        client = get_redis_client()
        raw = await client.getdel(key)
    except RedisError as exc:
        logger.error("Redis unavailable consuming OAuth state: %s", exc)
        raise GoogleOAuthError("Authentication state storage is temporarily unavailable.") from exc

    if not raw:
        raise GoogleOAuthError("Invalid or expired OAuth state.")

    data = json.loads(raw)
    if not constant_time_compare(hash_token(bind_token), data.get("bind_hash", "")):
        raise GoogleOAuthError("OAuth browser binding mismatch.")

    raw_user_id = data.get("user_id")
    return OAuthTransaction(
        nonce=data["nonce"],
        code_verifier=data["code_verifier"],
        mode=data.get("mode", "login"),
        user_id=uuid.UUID(raw_user_id) if raw_user_id else None,
    )


async def exchange_code_for_tokens(code: str, code_verifier: str) -> dict[str, Any]:
    """Exchange Google authorization code and PKCE verifier for tokens."""
    settings = get_settings()
    async with AsyncOAuth2Client(
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        redirect_uri=settings.GOOGLE_REDIRECT_URI,
    ) as client:
        try:
            token_data = await client.fetch_token(
                GOOGLE_TOKEN_URL,
                code=code,
                code_verifier=code_verifier,
            )
        except Exception as exc:
            logger.warning("Google token exchange failed: %s", exc)
            raise GoogleOAuthError("Failed to exchange authorization code with Google.") from exc

    if "id_token" not in token_data:
        raise GoogleOAuthError("Google response did not include an ID token.")
    return dict(token_data)


async def fetch_google_jwks() -> dict[str, Any]:
    """Fetch Google's public JSON Web Key Set."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(GOOGLE_JWKS_URL)
        response.raise_for_status()
        return response.json()


async def verify_google_id_token(id_token: str, expected_nonce: str) -> GoogleIdentity:
    """Validate Google OIDC ID token signature, issuer, audience, expiration, and nonce."""
    settings = get_settings()
    try:
        unverified_header = jwt.get_unverified_header(id_token)
        kid = unverified_header.get("kid")
        jwks_data = await fetch_google_jwks()
        jwk_dict = next(
            (key for key in jwks_data.get("keys", []) if key.get("kid") == kid),
            None,
        )
        if jwk_dict is None:
            raise GoogleOAuthError("Matching Google signing key not found.")

        public_key = jwt.PyJWK(jwk_dict).key
        claims = jwt.decode(
            id_token,
            key=public_key,
            algorithms=[unverified_header.get("alg", "RS256")],
            audience=settings.GOOGLE_CLIENT_ID,
            options={"require": ["sub", "iss", "aud", "exp", "nonce"]},
        )
    except GoogleOAuthError:
        raise
    except Exception as exc:
        logger.warning("Google ID token validation failed: %s", exc)
        raise GoogleOAuthError("Invalid Google identity token.") from exc

    if claims.get("iss") not in GOOGLE_ISSUERS:
        raise GoogleOAuthError("Invalid Google token issuer.")

    if not constant_time_compare(str(claims.get("nonce", "")), expected_nonce):
        raise GoogleOAuthError("Invalid Google token nonce.")

    email = str(claims.get("email", "")).strip().lower()
    email_verified = bool(claims.get("email_verified", False))
    if not email or not email_verified:
        raise GoogleOAuthError("Google account must have a verified email address.")

    full_name = str(claims.get("name") or email.split("@")[0]).strip()[:120]
    avatar_url = claims.get("picture")
    return GoogleIdentity(
        sub=str(claims["sub"]),
        email=email,
        email_verified=email_verified,
        full_name=full_name,
        avatar_url=str(avatar_url)[:512] if avatar_url else None,
    )


async def create_pending_google_registration(identity: GoogleIdentity) -> str:
    """Store a short-lived pending Google OAuth onboarding transaction in Redis."""
    settings = get_settings()
    pending_token = generate_opaque_token(32)
    key = f"oauth:pending:{hash_token(pending_token)}"
    payload = {
        "sub": identity.sub,
        "email": identity.email,
        "email_verified": identity.email_verified,
        "full_name": identity.full_name,
        "avatar_url": identity.avatar_url,
    }
    try:
        client = get_redis_client()
        await client.set(
            key,
            json.dumps(payload),
            ex=settings.OAUTH_PENDING_REGISTRATION_TTL_SECONDS,
        )
    except RedisError as exc:
        logger.error("Redis unavailable storing pending Google registration: %s", exc)
        raise GoogleOAuthError("Registration state storage is temporarily unavailable.") from exc
    return pending_token


async def peek_pending_google_registration(pending_token: str | None) -> GoogleIdentity:
    """Read a pending Google OAuth onboarding transaction without consuming it."""
    if not pending_token:
        raise GoogleOAuthError("Missing pending Google registration session.")
    key = f"oauth:pending:{hash_token(pending_token)}"
    try:
        client = get_redis_client()
        raw = await client.get(key)
    except RedisError as exc:
        logger.error("Redis unavailable reading pending Google registration: %s", exc)
        raise GoogleOAuthError("Registration state storage is temporarily unavailable.") from exc
    if not raw:
        raise GoogleOAuthError("Pending Google registration has expired or is invalid.")
    data = json.loads(raw)
    return GoogleIdentity(
        sub=data["sub"],
        email=data["email"],
        email_verified=bool(data.get("email_verified", True)),
        full_name=data["full_name"],
        avatar_url=data.get("avatar_url"),
    )


async def consume_pending_google_registration(pending_token: str | None) -> GoogleIdentity:
    """Atomically retrieve and consume a pending Google OAuth onboarding transaction."""
    if not pending_token:
        raise GoogleOAuthError("Missing pending Google registration session.")
    key = f"oauth:pending:{hash_token(pending_token)}"
    try:
        client = get_redis_client()
        raw = await client.getdel(key)
    except RedisError as exc:
        logger.error("Redis unavailable consuming pending Google registration: %s", exc)
        raise GoogleOAuthError("Registration state storage is temporarily unavailable.") from exc
    if not raw:
        raise GoogleOAuthError("Pending Google registration has expired or is invalid.")
    data = json.loads(raw)
    return GoogleIdentity(
        sub=data["sub"],
        email=data["email"],
        email_verified=bool(data.get("email_verified", True)),
        full_name=data["full_name"],
        avatar_url=data.get("avatar_url"),
    )
