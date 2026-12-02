"""Content safety checks for public Aryashop listings."""

from __future__ import annotations

import re
import unicodedata

# Keep this list conservative: clear insults/profanity only, to avoid blocking
# ordinary Persian or multilingual words by accidental substring matches.
_BLOCKED_PHRASES = {
    "fa": (
        "مادرجنده", "مادر قحبه", "مادرقحبه", "حرومزاده", "بی ناموس",
        "بیناموس", "جنده", "کصکش", "کسکش", "کونده", "کیرم",
    ),
    "en": ("fuck", "fucker", "motherfucker", "bitch", "whore", "slut", "cunt"),
}
_CREDENTIAL_PHRASES = (
    "password", "login code", "recovery code", "session string",
    "رمز عبور", "کد ورود", "کد تایید", "کد تأیید", "سشن",
)


def normalize_filter_text(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    value = value.translate(str.maketrans({"ي": "ی", "ك": "ک", "ۀ": "ه"}))
    value = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", value)
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip()


def listing_rejection_reason(value: str) -> str | None:
    normalized = normalize_filter_text(value)
    if any(phrase in normalized for phrase in _CREDENTIAL_PHRASES):
        return "credentials"
    padded = f" {normalized} "
    for phrases in _BLOCKED_PHRASES.values():
        for phrase in phrases:
            if f" {normalize_filter_text(phrase)} " in padded:
                return "profanity"
    return None
