TEXTS = {
    "fa": {
        "welcome": "✨ به <b>Aryashop</b> خوش اومدی!\nبازار آگهی‌های مرتب، سریع و امن تو همین‌جاست.",
        "tagline": "🌈 یه آگهی خوب، یه شروع تازه!",
        "post": "🪄 ثبت آگهی جدید",
        "my_ads": "📦 آگهی‌های من",
        "language": "🌐 زبان",
        "help": "💎 راهنما و قوانین",
        "admin": "👑 پنل مدیریت",
        "help_text": "برای ثبت آگهی روی «ثبت آگهی جدید» بزن. آگهی‌ها پیش از انتشار توسط مدیر بررسی می‌شن.\n\nاطلاعات ورود، رمزها و کدهای خصوصی رو منتشر نکن.",
        "choose_language": "زبان رابط کاربری رو انتخاب کن:",
        "language_saved": "زبان ذخیره شد ✅",
        "no_ads": "هنوز آگهی ثبت نکردی. اولین آگهی رو بساز! 🌟",
        "cancel": "✖️ لغو",
        "done": "✅ پایان تصاویر",
        "skip": "⏭ بدون تصویر",
        "back": "↩️ بازگشت",
    },
    "en": {
        "welcome": "✨ Welcome to <b>Aryashop</b>!\nA cleaner, faster and safer place for your listings.",
        "tagline": "🌈 Your next great listing starts here!",
        "post": "🪄 Create a listing",
        "my_ads": "📦 My listings",
        "language": "🌐 Language",
        "help": "💎 Help & rules",
        "admin": "👑 Admin panel",
        "help_text": "Tap “Create a listing” to publish. Every listing is reviewed before it appears in channels.\n\nNever post passwords, login codes, or private credentials.",
        "choose_language": "Choose your interface language:",
        "language_saved": "Language saved ✅",
        "no_ads": "You have no listings yet. Create your first one! 🌟",
        "cancel": "✖️ Cancel",
        "done": "✅ Finish media",
        "skip": "⏭ No media",
        "back": "↩️ Back",
    },
}


def t(language: str, key: str) -> str:
    lang = language if language in TEXTS else "fa"
    return TEXTS[lang].get(key, TEXTS["fa"].get(key, key))
