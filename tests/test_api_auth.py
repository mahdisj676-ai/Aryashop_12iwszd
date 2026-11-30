import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

import pytest

from app.api import create_session_token, read_session_token, verify_telegram_init_data

BOT_TOKEN = "123456789:abcdefghijklmnopqrstuvwxyzABCDEFG123456"


def make_init_data(user: dict, auth_date: int, bot_token: str = BOT_TOKEN) -> str:
    values = {
        "auth_date": str(auth_date),
        "user": json.dumps(user, separators=(",", ":"), ensure_ascii=False),
    }
    check = "\n".join(f"{key}={value}" for key, value in sorted(values.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    values["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(values)


def test_telegram_init_data_signature_is_verified(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "bot_token", BOT_TOKEN)
    now = int(time.time())
    raw = make_init_data({"id": 12345, "first_name": "Arya", "language_code": "tr"}, now)
    verified = verify_telegram_init_data(raw, now=now)
    assert verified["user"]["id"] == 12345
    assert verified["auth_date"] == now


def test_tampered_telegram_init_data_is_rejected():
    now = int(time.time())
    raw = make_init_data({"id": 12345, "first_name": "Arya"}, now)
    with pytest.raises(ValueError):
        verify_telegram_init_data(raw + "x", bot_token=BOT_TOKEN, now=now)


def test_expired_telegram_init_data_is_rejected():
    now = int(time.time())
    raw = make_init_data({"id": 12345, "first_name": "Arya"}, now - 90_000)
    with pytest.raises(ValueError, match="expired"):
        verify_telegram_init_data(raw, bot_token=BOT_TOKEN, now=now)


def test_signed_api_session_expires_and_detects_tampering(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "bot_token", BOT_TOKEN)
    token, expires_at = create_session_token(98765, now=1_000)
    assert read_session_token(token, now=1_001) == 98765
    assert expires_at == 4_600
    with pytest.raises(ValueError):
        read_session_token(token, now=expires_at)
    with pytest.raises(ValueError):
        read_session_token(token + "x", now=1_001)
