from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from app.config import settings


def _button(text: str, callback: str, style: str | None = None, emoji_id: str | None = None):
    kwargs = {"text": text, "callback_data": callback}
    if style:
        kwargs["style"] = style
    if emoji_id:
        kwargs["icon_custom_emoji_id"] = emoji_id
    return InlineKeyboardButton(**kwargs)


def _reply_button(text: str, style: str | None = None, emoji_id: str | None = None):
    kwargs = {"text": text}
    if style:
        kwargs["style"] = style
    if emoji_id:
        kwargs["icon_custom_emoji_id"] = emoji_id
    return KeyboardButton(**kwargs)


def persistent_menu(is_admin: bool = False, language: str = "fa") -> ReplyKeyboardMarkup:
    """Permanent, color-styled menu shown below the Telegram message input."""
    if language == "en":
        rows = [
            [_reply_button("🛍 Browse listings", "success", settings.emoji_home_id)],
            [
                _reply_button("➕ Create listing", "primary", settings.emoji_add_id),
                _reply_button("📦 My listings", "primary", settings.emoji_ads_id),
            ],
            [
                _reply_button("🔎 Search", "primary"),
                _reply_button("💬 Support", "success"),
            ],
            [
                _reply_button("🌐 Language", "primary"),
                _reply_button("💎 Help & rules", "primary", settings.emoji_help_id),
            ],
        ]
        if is_admin:
            rows.append([
                _reply_button("👑 Admin panel", "success", settings.emoji_admin_id)
            ])
        placeholder = "Choose an Aryashop section…"
    else:
        rows = [
            [_reply_button("🛍 مشاهده آگهی‌ها", "success", settings.emoji_home_id)],
            [
                _reply_button("➕ ثبت آگهی", "primary", settings.emoji_add_id),
                _reply_button("📦 آگهی‌های من", "primary", settings.emoji_ads_id),
            ],
            [
                _reply_button("🔎 جست‌وجو", "primary"),
                _reply_button("💬 پشتیبانی", "success"),
            ],
            [
                _reply_button("🌐 تغییر زبان", "primary"),
                _reply_button("💎 راهنما و قوانین", "primary", settings.emoji_help_id),
            ],
        ]
        if is_admin:
            rows.append([
                _reply_button("👑 پنل مدیریت", "success", settings.emoji_admin_id)
            ])
        placeholder = "یکی از بخش‌های آریاشاپ رو انتخاب کن…"

    return ReplyKeyboardMarkup(
        keyboard=rows,
        is_persistent=True,
        resize_keyboard=True,
        input_field_placeholder=placeholder,
    )


def main_menu(is_admin: bool = False, language: str = "fa") -> InlineKeyboardMarkup:
    if language == "en":
        rows = [
            [
                _button("🪄 Create listing", "menu:newad", "primary", settings.emoji_add_id),
                _button("🔎 Explore", "menu:search", "primary", settings.emoji_home_id),
            ],
            [
                _button("📦 My listings", "menu:myads", "primary", settings.emoji_ads_id),
                _button("🌐 Language", "menu:language"),
            ],
            [
                _button("💬 Support", "menu:support", "success"),
                _button("💎 Help & rules", "menu:help", "primary", settings.emoji_help_id),
            ],
        ]
        if is_admin:
            rows.append([_button("👑 Admin dashboard", "admin:home", "success", settings.emoji_admin_id)])
    else:
        rows = [
            [
                _button("🪄 ثبت آگهی", "menu:newad", "primary", settings.emoji_add_id),
                _button("🔎 جست‌وجو", "menu:search", "primary", settings.emoji_home_id),
            ],
            [
                _button("📦 آگهی‌های من", "menu:myads", "primary", settings.emoji_ads_id),
                _button("🌐 تغییر زبان", "menu:language"),
            ],
            [
                _button("💬 پشتیبانی", "menu:support", "success"),
                _button("💎 راهنما و قوانین", "menu:help", "primary", settings.emoji_help_id),
            ],
        ]
        if is_admin:
            rows.append([_button("👑 پنل مدیریت", "admin:home", "success", settings.emoji_admin_id)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def moderation_keyboard(ad_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _button("✅ Approve", f"ad:approve:{ad_id}", "success"),
                _button("⛔ Reject with reason", f"ad:reject:{ad_id}", "danger"),
            ],
            [_button("🚩 Report queue", "admin:reports", "primary")],
        ]
    )


def rejection_cancel_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [_button("✖️ Cancel rejection", "adreject:cancel", "danger")]
    ])


def media_step_keyboard(has_media: bool = False, language: str = "fa"):
    if language == "en":
        done_text = "✅ Finish media"
        skip_text = "⏭ Continue without media"
        cancel_text = "✖️ Cancel"
    else:
        done_text = "✅ پایان فایل‌ها"
        skip_text = "⏭ بدون فایل ادامه بده"
        cancel_text = "✖️ لغو"
    if has_media:
        return InlineKeyboardMarkup(inline_keyboard=[
            [_button(done_text, "admedia:done", "success")],
            [_button(cancel_text, "admedia:cancel", "danger")],
        ])
    return InlineKeyboardMarkup(inline_keyboard=[
        [_button(skip_text, "admedia:skip", "primary")],
        [_button(cancel_text, "admedia:cancel", "danger")],
    ])


def language_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            _button("🇮🇷 فارسی", "lang:fa", "primary"),
            _button("🇬🇧 English", "lang:en", "primary"),
        ]
    ])


def contact_keyboard(bot_username: str, ad_id: int, language: str = "en"):
    if language == "fa":
        contact_text = "💬 ارتباط با آگهی‌دهنده"
        report_text = "🚩 گزارش آگهی"
    else:
        contact_text = "💬 Contact advertiser"
        report_text = "🚩 Report listing"
    return InlineKeyboardMarkup(inline_keyboard=[
        [_button(contact_text, f"contact:ad:{ad_id}", "primary")],
        [_button(report_text, f"report:ad:{ad_id}", "danger")],
    ])


def admin_dashboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            _button("📊 Overview", "admin:stats", "primary"),
            _button("🕒 Pending ads", "admin:pending", "success"),
        ],
        [
            _button("💬 Support inbox", "admin:support", "success"),
            _button("🚩 Reports", "admin:reports", "danger"),
        ],
        [
            _button("📣 Channels", "admin:channels", "primary"),
            _button("🛡️ Team & roles", "admin:team", "primary"),
        ],
        [
            _button("🧾 Recent ads", "admin:recent", "primary"),
            _button("🔄 Refresh", "admin:home", "success"),
        ],
    ])


def report_keyboard(report_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            _button("✅ Reviewed", f"report:close:{report_id}", "success"),
            _button("🗑 Dismiss", f"report:dismiss:{report_id}", "danger"),
        ]
    ])


def support_ticket_keyboard(ticket_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            _button("✅ Close ticket", f"support:close:{ticket_id}", "success"),
        ]
    ])


def support_cancel_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [_button("✖️ Cancel", "support:cancel", "danger")]
    ])


def ad_admin_panel_keyboard(ad_id: int):
    return moderation_keyboard(ad_id)
