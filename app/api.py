import hashlib
import hmac
import json
import time
from contextlib import asynccontextmanager
from urllib.parse import parse_qsl

import asyncpg
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.config import settings
from app.i18n import normalize_language

SESSION_TTL_SECONDS = 3600
MAX_INIT_DATA_AGE_SECONDS = 86400


def verify_telegram_init_data(init_data: str, bot_token: str | None = None, now: int | None = None) -> dict:
    """Verify Telegram Mini App initData with Telegram's bot-token HMAC algorithm."""
    token = bot_token or settings.bot_token
    if not init_data or len(init_data) > 16_384:
        raise ValueError("Invalid init data length")
    pairs = parse_qsl(init_data, keep_blank_values=True, strict_parsing=True)
    if not pairs or len(dict(pairs)) != len(pairs):
        raise ValueError("Invalid or duplicate init data fields")
    values = dict(pairs)
    received_hash = values.pop("hash", None)
    if not received_hash or len(received_hash) != 64:
        raise ValueError("Missing init data hash")
    data_check_string = "\n".join(f"{key}={value}" for key, value in sorted(values.items()))
    secret_key = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    expected_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_hash, received_hash):
        raise ValueError("Telegram init data signature mismatch")
    try:
        auth_date = int(values["auth_date"])
        user = json.loads(values["user"])
        user_id = int(user["id"])
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError("Missing or invalid Telegram user data") from exc
    current_time = int(time.time()) if now is None else now
    if auth_date > current_time + 60:
        raise ValueError("Telegram init data is from the future")
    if current_time - auth_date > MAX_INIT_DATA_AGE_SECONDS:
        raise ValueError("Telegram init data has expired")
    if user_id <= 0:
        raise ValueError("Invalid Telegram user id")
    return {"user": user, "auth_date": auth_date}


def _session_key() -> bytes:
    return hashlib.sha256((settings.bot_token + "|Aryashop Mini App session v1").encode()).digest()


def create_session_token(user_id: int, now: int | None = None) -> tuple[str, int]:
    issued_at = int(time.time()) if now is None else now
    expires_at = issued_at + SESSION_TTL_SECONDS
    payload = json.dumps({"sub": int(user_id), "exp": expires_at}, separators=(",", ":"), sort_keys=True).encode()
    encoded = __import__("base64").urlsafe_b64encode(payload).rstrip(b"=").decode()
    signature = hmac.new(_session_key(), encoded.encode(), hashlib.sha256).digest()
    encoded_signature = __import__("base64").urlsafe_b64encode(signature).rstrip(b"=").decode()
    return encoded + "." + encoded_signature, expires_at


def read_session_token(token: str, now: int | None = None) -> int:
    import base64
    try:
        encoded, supplied_signature = token.split(".", 1)
        expected_signature = hmac.new(_session_key(), encoded.encode(), hashlib.sha256).digest()
        supplied = base64.urlsafe_b64decode(supplied_signature + "=" * (-len(supplied_signature) % 4))
        if not hmac.compare_digest(supplied, expected_signature):
            raise ValueError("Invalid session signature")
        payload_raw = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
        payload = json.loads(payload_raw)
        current_time = int(time.time()) if now is None else now
        user_id = int(payload["sub"])
        if user_id <= 0 or int(payload["exp"]) <= current_time:
            raise ValueError("Expired or invalid session")
        return user_id
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid or expired session token") from exc


class TelegramAuthRequest(BaseModel):
    init_data: str = Field(min_length=1, max_length=16_384)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.db = await asyncpg.create_pool(settings.database_url, min_size=1, max_size=10)
    try:
        yield
    finally:
        await app.state.db.close()


app = FastAPI(title="Aryashop API", version="1.0.0", description="Authenticated API for the Aryashop Telegram Mini App.", lifespan=lifespan)
if settings.mini_app_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.mini_app_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )


@app.get("/health")
async def health():
    return {"status": "ok", "service": "aryashop-api"}


@app.post("/api/v1/auth/telegram")
async def authenticate_telegram(payload: TelegramAuthRequest):
    try:
        verified = verify_telegram_init_data(payload.init_data)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Telegram authentication failed") from exc
    user = verified["user"]
    user_id = int(user["id"])
    username = user.get("username")
    language = normalize_language(user.get("language_code"))
    await app.state.db.execute(
        """
        INSERT INTO users(user_id, username, language) VALUES($1, $2, $3)
        ON CONFLICT(user_id) DO UPDATE SET username = EXCLUDED.username
        """,
        user_id, username, language,
    )
    access_token, expires_at = create_session_token(user_id)
    return {
        "access_token": access_token,
        "token_type": "Bearer",
        "expires_in": max(0, expires_at - int(time.time())),
        "user": {
            "id": user_id,
            "username": username,
            "first_name": user.get("first_name", ""),
            "language": language,
        },
    }


@app.get("/api/v1/me")
async def get_current_profile(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer token required")
    try:
        user_id = read_session_token(authorization[7:].strip())
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Session expired; authenticate again") from exc
    row = await app.state.db.fetchrow(
        "SELECT user_id, username, language, created_at FROM users WHERE user_id = $1",
        user_id,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "id": row["user_id"],
        "username": row["username"],
        "language": normalize_language(row["language"]),
        "created_at": row["created_at"].isoformat(),
    }
