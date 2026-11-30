from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.config import settings


def _button(text: str, callback: str, style: str | None = None, emoji_id: str | None = None):
    kwargs = {"text": text, "callback_data": callback}
    if style:
        kwargs["style"] = style
    if emoji_id:
        kwargs["icon_custom_emoji_id"] = emoji_id
    return InlineKeyboardButton(**kwargs)


def main_menu(is_admin: bool = False) -> InlineKeyboardMarkup:
    rows = [
        [
            _button("🪄 Create listing", "menu:newad", "primary", settings.emoji_add_id),
            _button("🔎 Explore", "menu:search", "primary"),
        ],
        [
            _button("📦 My listings", "menu:myads", "primary", settings.emoji_ads_id),
            _button("🌐 Language", "menu:language"),
        ],
        [
            _button("💎 Help & rules", "menu:help", "success", settings.emoji_help_id),
        ],
    ]
    if is_admin:
        rows.append([_button("👑 Admin dashboard", "admin:home", "success", settings.emoji_admin_id)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def moderation_keyboard(ad_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _button("✅ Approve", f"ad:approve:{ad_id}", "success"),
                _button("⛔ Reject", f"ad:reject:{ad_id}", "danger"),
            ],
            [_button("🚩 Report queue", "admin:reports", "primary")],
        ]
    )


def media_step_keyboard(has_media: bool = False):
    if has_media:
        return InlineKeyboardMarkup(inline_keyboard=[
            [_button("✅ Finish media", "admedia:done", "success")],
            [_button("✖️ Cancel", "admedia:cancel", "danger")],
        ])
    return InlineKeyboardMarkup(inline_keyboard=[
        [_button("⏭ Continue without media", "admedia:skip", "primary")],
        [_button("✖️ Cancel", "admedia:cancel", "danger")],
    ])


def language_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            _button("🇮🇷 فارسی", "lang:fa", "primary"),
            _button("🇬🇧 English", "lang:en", "primary"),
        ]
    ])


def contact_keyboard(bot_username: str, ad_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [_button("💬 Contact advertiser", f"contact:ad:{ad_id}", "primary")],
        [_button("🚩 Report listing", f"report:ad:{ad_id}", "danger")],
    ])


def admin_dashboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            _button("📊 Overview", "admin:stats", "primary"),
            _button("🕒 Pending ads", "admin:pending", "success"),
        ],
        [
            _button("📣 Channels", "admin:channels", "primary"),
            _button("🛡️ Team & roles", "admin:team", "primary"),
        ],
        [
            _button("🚩 Reports", "admin:reports", "danger"),
            _button("🧾 Recent ads", "admin:recent", "primary"),
        ],
        [_button("🔄 Refresh", "admin:home", "success")],
    ])


def report_keyboard(report_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            _button("✅ Reviewed", f"report:close:{report_id}", "success"),
            _button("🗑 Dismiss", f"report:dismiss:{report_id}", "danger"),
        ]
    ])


def ad_admin_panel_keyboard(ad_id: int):
    return moderation_keyboard(ad_id)
