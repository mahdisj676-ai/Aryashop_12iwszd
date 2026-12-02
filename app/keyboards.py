from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from app.config import settings
from app.i18n import LANGUAGE_NAMES, LANGUAGES, t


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
    """Permanent, localized menu shown below the Telegram message input."""
    rows = [
        [_reply_button(t(language, "browse"), "success", settings.emoji_home_id)],
        [
            _reply_button(t(language, "post"), "primary", settings.emoji_add_id),
            _reply_button(t(language, "my_ads"), "primary", settings.emoji_ads_id),
        ],
        [
            _reply_button(t(language, "search"), "primary"),
            _reply_button(t(language, "support"), "success"),
        ],
        [
            _reply_button(t(language, "language"), "primary"),
            _reply_button(t(language, "help"), "primary", settings.emoji_help_id),
        ],
        [
            _reply_button(t(language, "categories"), "primary"),
            _reply_button(t(language, "favorites"), "success"),
        ],
    ]
    if is_admin:
        rows.append([_reply_button(t(language, "admin"), "success", settings.emoji_admin_id)])
    placeholders = {
        "fa": "یکی از بخش‌های آریاشاپ رو انتخاب کن…",
        "en": "Choose an Aryashop section…",
        "tr": "Aryashop bölümünü seçin…",
        "ar": "اختر أحد أقسام Aryashop…",
        "de": "Wähle einen Aryashop-Bereich…",
        "ru": "Выберите раздел Aryashop…",
    }
    return ReplyKeyboardMarkup(
        keyboard=rows, is_persistent=True, resize_keyboard=True,
        input_field_placeholder=placeholders.get(language, placeholders["fa"]),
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
                _button("🗂 Categories", "menu:categories", "primary"),
                _button("⭐ Favorites", "menu:favorites", "success"),
            ],
            [
                _button("💬 Support", "menu:support", "success"),
                _button("💎 Help & rules", "menu:help", "primary", settings.emoji_help_id),
            ],
        ]
        if is_admin:
            rows.append([_button("👑 Admin dashboard", "admin:home", "success", settings.emoji_admin_id)])
    elif language == "fa":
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
                _button("🗂 دسته‌بندی‌ها", "menu:categories", "primary"),
                _button("⭐ ذخیره‌شده‌ها", "menu:favorites", "success"),
            ],
            [
                _button("💬 پشتیبانی", "menu:support", "success"),
                _button("💎 راهنما و قوانین", "menu:help", "primary", settings.emoji_help_id),
            ],
        ]
        if is_admin:
            rows.append([_button("👑 پنل مدیریت", "admin:home", "success", settings.emoji_admin_id)])
    else:
        rows = [
            [
                _button(t(language, "post"), "menu:newad", "primary", settings.emoji_add_id),
                _button(t(language, "browse"), "menu:search", "primary", settings.emoji_home_id),
            ],
            [
                _button(t(language, "my_ads"), "menu:myads", "primary", settings.emoji_ads_id),
                _button(t(language, "language"), "menu:language"),
            ],
            [
                _button(t(language, "categories"), "menu:categories", "primary"),
                _button(t(language, "favorites"), "menu:favorites", "success"),
            ],
            [
                _button(t(language, "support"), "menu:support", "success"),
                _button(t(language, "help"), "menu:help", "primary", settings.emoji_help_id),
            ],
        ]
        if is_admin:
            rows.append([_button(t(language, "admin"), "admin:home", "success", settings.emoji_admin_id)])
    return InlineKeyboardMarkup(inline_keyboard=rows)

CATEGORY_LABELS = {
    "fa": {
        "electronics": "📱 دیجیتال", "vehicles": "🚗 خودرو",
        "property": "🏠 املاک", "services": "🛠 خدمات",
        "gaming": "🎮 بازی و سرگرمی", "other": "📦 سایر",
    },
    "en": {
        "electronics": "📱 Electronics", "vehicles": "🚗 Vehicles",
        "property": "🏠 Property", "services": "🛠 Services",
        "gaming": "🎮 Gaming", "other": "📦 Other",
    },
    "tr": {
        "electronics": "📱 Elektronik", "vehicles": "🚗 Araçlar",
        "property": "🏠 Emlak", "services": "🛠 Hizmetler",
        "gaming": "🎮 Oyun", "other": "📦 Diğer",
    },
    "ar": {
        "electronics": "📱 إلكترونيات", "vehicles": "🚗 مركبات",
        "property": "🏠 عقارات", "services": "🛠 خدمات",
        "gaming": "🎮 ألعاب", "other": "📦 أخرى",
    },
    "de": {
        "electronics": "📱 Elektronik", "vehicles": "🚗 Fahrzeuge",
        "property": "🏠 Immobilien", "services": "🛠 Dienste",
        "gaming": "🎮 Gaming", "other": "📦 Sonstiges",
    },
    "ru": {
        "electronics": "📱 Электроника", "vehicles": "🚗 Транспорт",
        "property": "🏠 Недвижимость", "services": "🛠 Услуги",
        "gaming": "🎮 Игры", "other": "📦 Другое",
    },
}


def phone_request_keyboard(language: str = "fa") -> ReplyKeyboardMarkup:
    labels = {
        "fa": ("📱 تأیید شماره با تلگرام", "برای ادامه، دکمه تأیید شماره را بزن"),
        "en": ("📱 Share my phone number", "Tap the button to verify your account"),
        "tr": ("📱 Telefon numaramı paylaş", "Hesabını doğrulamak için düğmeye dokun"),
        "ar": ("📱 مشاركة رقم هاتفي", "اضغط الزر للتحقق من حسابك"),
        "de": ("📱 Meine Nummer teilen", "Tippe zum Bestätigen deines Kontos auf die Schaltfläche"),
        "ru": ("📱 Поделиться номером", "Нажмите кнопку, чтобы подтвердить аккаунт"),
    }
    button_text, placeholder = labels.get(language, labels["en"])
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=button_text, request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder=placeholder,
    )


def category_keyboard(language: str = "fa", prefix: str = "adcat") -> InlineKeyboardMarkup:
    labels = CATEGORY_LABELS.get(language, CATEGORY_LABELS["en"])
    keys = list(labels)
    rows = [
        [_button(labels[keys[0]], f"{prefix}:{keys[0]}", "primary"),
         _button(labels[keys[1]], f"{prefix}:{keys[1]}", "primary")],
        [_button(labels[keys[2]], f"{prefix}:{keys[2]}", "primary"),
         _button(labels[keys[3]], f"{prefix}:{keys[3]}", "primary")],
        [_button(labels[keys[4]], f"{prefix}:{keys[4]}", "primary"),
         _button(labels[keys[5]], f"{prefix}:{keys[5]}", "primary")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def category_filter_keyboard(language: str = "fa") -> InlineKeyboardMarkup:
    labels = CATEGORY_LABELS.get(language, CATEGORY_LABELS["en"])
    rows = [[_button("🌈 All" if language == "en" else "🌈 همه", "category:filter:all:0", "success")]]
    keys = list(labels)
    for i in range(0, len(keys), 2):
        rows.append([
            _button(labels[keys[i]], f"category:filter:{keys[i]}:0", "primary"),
            _button(labels[keys[i + 1]], f"category:filter:{keys[i + 1]}:0", "primary"),
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def moderation_keyboard(ad_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            _button("✅ Approve", f"ad:approve:{ad_id}", "success"),
            _button("⛔ Reject with reason", f"ad:reject:{ad_id}", "danger"),
        ],
        [_button("📎 Preview attachments", f"admin:admedia:{ad_id}", "primary")],
        [_button("🚩 Report queue", "admin:reports", "primary")],
    ])


def rejection_cancel_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[[_button("✖️ Cancel rejection", "adreject:cancel", "danger")]])


def media_step_keyboard(has_media: bool = False, language: str = "fa"):
    if has_media:
        return InlineKeyboardMarkup(inline_keyboard=[
            [_button(t(language, "done"), "admedia:done", "success")],
            [_button(t(language, "cancel"), "admedia:cancel", "danger")],
        ])
    return InlineKeyboardMarkup(inline_keyboard=[
        [_button(t(language, "skip"), "admedia:skip", "primary")],
        [_button(t(language, "cancel"), "admedia:cancel", "danger")],
    ])


def language_keyboard():
    buttons = [_button(LANGUAGE_NAMES[language], f"lang:{language}", "primary") for language in LANGUAGES]
    return InlineKeyboardMarkup(inline_keyboard=[buttons[0:2], buttons[2:4], buttons[4:6]])


def contact_keyboard(bot_username: str, ad_id: int, language: str = "en"):
    if language == "fa":
        contact_text, report_text = "💬 ارتباط با آگهی‌دهنده", "🚩 گزارش آگهی"
    else:
        contact_text, report_text = "💬 Contact advertiser", "🚩 Report listing"
    return InlineKeyboardMarkup(inline_keyboard=[
        [_button(contact_text, f"contact:ad:{ad_id}", "primary")],
        [_button(report_text, f"report:ad:{ad_id}", "danger")],
    ])


def admin_dashboard(is_owner: bool = False):
    rows = [
        [_button("📊 Overview", "admin:stats", "primary"), _button("🕒 Pending ads", "admin:pending", "success")],
        [_button("💬 Support inbox", "admin:support", "success"), _button("🚩 Reports", "admin:reports", "danger")],
        [_button("📣 Channels", "admin:channels", "primary"), _button("🛡️ Team & roles", "admin:team", "primary")],
        [_button("🧾 Recent ads", "admin:recent", "primary"), _button("🔄 Refresh", "admin:home", "success")],
        [_button("📈 Advanced analytics", "admin:analytics", "success")],
    ]
    if is_owner:
        rows.append([
            _button("👥 کاربران و پروفایل‌ها", "admin:users:0", "primary"),
            _button("📚 گزارش فعالیت‌ها", "admin:activity:all:0", "success"),
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def report_keyboard(report_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[[
        _button("✅ Reviewed", f"report:close:{report_id}", "success"),
        _button("🗑 Dismiss", f"report:dismiss:{report_id}", "danger"),
    ]])


def support_ticket_keyboard(ticket_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[[_button("✅ Close ticket", f"support:close:{ticket_id}", "success")]])


def support_cancel_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[[_button("✖️ Cancel", "support:cancel", "danger")]])


def ad_admin_panel_keyboard(ad_id: int):
    return moderation_keyboard(ad_id)
