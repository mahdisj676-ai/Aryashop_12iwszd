"""Privacy-conscious classification of bot interactions for the admin activity log."""

from __future__ import annotations

from app.i18n import LANGUAGES, t


_COMMAND_CATEGORIES = {
    "/start": "account",
    "/newad": "ads",
    "/myads": "ads",
    "/search": "search",
    "/support": "support",
    "/language": "language",
    "/favorites": "browse",
    "/cancel": "interaction",
}

_CALLBACK_CATEGORIES = {
    "admin": "admin",
    "categories": "browse",
    "favorites": "browse",
    "ad": "ads",
    "adcontact": "ads",
    "admedia": "ads",
    "browse": "browse",
    "contact": "contact",
    "category": "browse",
    "favorite": "browse",
    "seller": "browse",
    "lang": "language",
    "menu": "menu",
    "report": "report",
    "support": "support",
}

_MENU_ACTION_CATEGORIES = {
    "browse": "browse",
    "post": "ads",
    "my_ads": "ads",
    "search": "search",
    "support": "support",
    "language": "language",
    "categories": "browse",
    "favorites": "browse",
    "help": "other",
    "admin": "admin",
}
_MENU_LABELS = {
    t(language, key): key
    for language in LANGUAGES
    for key in _MENU_ACTION_CATEGORIES
}


def classify_interaction(event) -> tuple[str, str, dict, bool] | None:
    """Return category, action, safe details and whether this is the /start command.

    Message bodies, captions, phone numbers and uploaded file contents are never logged.
    Only private-chat interactions are included in the user activity history.
    """
    user = getattr(event, "from_user", None)
    if user is None:
        return None

    # CallbackQuery has .data and .message; don't log inline/group callbacks.
    if hasattr(event, "data") and hasattr(event, "message"):
        message = event.message
        chat = getattr(message, "chat", None) if message else None
        if not chat or getattr(chat, "type", None) != "private":
            return None

        raw = (getattr(event, "data", None) or "").strip()
        parts = raw.split(":")
        prefix = parts[0] if parts else "callback"
        if prefix == "menu" and len(parts) > 1:
            category = _MENU_ACTION_CATEGORIES.get(parts[1], "menu")
        else:
            category = _CALLBACK_CATEGORIES.get(prefix, "other")
        action = ":".join(parts[:2]) if len(parts) > 1 else prefix
        details = {"kind": "callback", "route": action[:64]}
        if len(parts) > 2 and parts[-1].isdigit():
            details["object_id"] = int(parts[-1])
        return category, action[:80], details, False

    # Message
    chat = getattr(event, "chat", None)
    if not chat or getattr(chat, "type", None) != "private":
        return None

    text = (getattr(event, "text", None) or "").strip()
    menu_key = _MENU_LABELS.get(text)
    if menu_key:
        return (
            _MENU_ACTION_CATEGORIES[menu_key],
            f"menu:{menu_key}",
            {"kind": "reply_menu", "item": menu_key},
            False,
        )
    if text.startswith("/"):
        token = text.split(maxsplit=1)[0].split("@", 1)[0].lower()
        category = _COMMAND_CATEGORIES.get(token, "interaction")
        action = token.lstrip("/") or "command"
        return category, action, {"kind": "command", "command": token}, token == "/start"

    content_type = getattr(event, "content_type", "text")
    kind = getattr(content_type, "value", content_type)
    return "interaction", "message_received", {"kind": str(kind)[:32]}, False
