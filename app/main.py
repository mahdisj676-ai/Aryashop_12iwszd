import asyncio
import logging
import html

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message, CallbackQuery, ReplyKeyboardRemove,
    BotCommand,
    BotCommandScopeChat,
    BotCommandScopeDefault,
)

from app.config import settings
from app.database import (
    create_pool, expire_due_ads, record_user_interaction,
    is_phone_verified, mark_phone_verified, is_user_blocked, get_user_language,
)
from app.handlers import ads, admin, start, support, features
from app.i18n import LANGUAGES, t
from app.telemetry import classify_interaction
from app.keyboards import phone_request_keyboard


def unwrap_update_event(update):
    """Return the message or callback query carried by an aiogram Update."""
    if isinstance(update, (Message, CallbackQuery)):
        return update
    return (
        getattr(update, "message", None)
        or getattr(update, "edited_message", None)
        or getattr(update, "callback_query", None)
    )


PHONE_MESSAGES = {
    "fa": {
        "prompt": "🔐 <b>تأیید اولیه حساب</b>\nبرای استفاده از آریاشاپ، دکمه زیر رو بزن تا تلگرام مخاطب خودت رو ارسال کنه. شماره تلفن ذخیره نمی‌شه؛ فقط وضعیت تأیید ثبت می‌شه.",
        "verified": "✅ شماره حساب تلگرامت تأیید شد. شماره در دیتابیس ذخیره نمی‌شه.",
        "mismatch": "⚠️ فقط مخاطبِ متعلق به حساب تلگرام خودت قابل تأییده. از دکمه «تأیید شماره با تلگرام» استفاده کن.",
        "callback": "🔐 برای ادامه، مخاطب متعلق به حساب خودت رو به اشتراک بذار.",
    },
    "en": {
        "prompt": "🔐 <b>Account verification</b>\nShare your own Telegram contact to continue. The phone number is not stored; only the verification status is kept.",
        "verified": "✅ Your Telegram account contact is verified. The phone number is not stored.",
        "mismatch": "⚠️ You can only verify by sharing the contact belonging to your own Telegram account.",
        "callback": "🔐 Share the contact belonging to your own account to continue.",
    },
    "tr": {
        "prompt": "🔐 <b>Hesap doğrulama</b>\nDevam etmek için kendi Telegram kişini paylaş. Telefon numaran saklanmaz; yalnızca doğrulama durumu kaydedilir.",
        "verified": "✅ Telegram hesabın doğrulandı. Telefon numaran veritabanına kaydedilmez.",
        "mismatch": "⚠️ Yalnızca kendi Telegram hesabına ait kişiyi paylaşarak doğrulama yapabilirsin.",
        "callback": "🔐 Devam etmek için kendi Telegram kişini paylaş.",
    },
    "ar": {
        "prompt": "🔐 <b>التحقق من الحساب</b>\nشارك جهة الاتصال الخاصة بحسابك على تيليجرام للمتابعة. لا يتم حفظ رقم الهاتف؛ يتم حفظ حالة التحقق فقط.",
        "verified": "✅ تم التحقق من حساب تيليجرام. لا يتم حفظ رقم هاتفك.",
        "mismatch": "⚠️ يمكنك التحقق فقط من خلال مشاركة جهة الاتصال المرتبطة بحسابك.",
        "callback": "🔐 شارك جهة الاتصال الخاصة بحسابك للمتابعة.",
    },
    "de": {
        "prompt": "🔐 <b>Kontoverifizierung</b>\nTeile deinen eigenen Telegram-Kontakt, um fortzufahren. Die Telefonnummer wird nicht gespeichert; nur der Prüfstatus bleibt erhalten.",
        "verified": "✅ Dein Telegram-Konto wurde bestätigt. Die Telefonnummer wird nicht gespeichert.",
        "mismatch": "⚠️ Du kannst nur den Kontakt bestätigen, der zu deinem eigenen Telegram-Konto gehört.",
        "callback": "🔐 Teile deinen eigenen Telegram-Kontakt, um fortzufahren.",
    },
    "ru": {
        "prompt": "🔐 <b>Проверка аккаунта</b>\nПоделитесь собственным контактом Telegram, чтобы продолжить. Номер телефона не сохраняется; записывается только статус проверки.",
        "verified": "✅ Аккаунт Telegram подтверждён. Номер телефона не сохраняется.",
        "mismatch": "⚠️ Подтвердить можно только контакт, принадлежащий вашему аккаунту Telegram.",
        "callback": "🔐 Поделитесь собственным контактом Telegram, чтобы продолжить.",
    },
}


def public_commands(language: str = "en") -> list[BotCommand]:
    items = [
        ("start", t(language, "cmd_start")),
        ("newad", t(language, "cmd_newad")),
        ("myads", t(language, "cmd_myads")),
        ("search", t(language, "cmd_search")),
        ("support", t(language, "cmd_support")),
        ("language", t(language, "cmd_language")),
    ]
    return [BotCommand(command=command, description=description) for command, description in items]

def staff_commands() -> list[BotCommand]:
    items = [
        ("start", "Open the main menu"),
        ("newad", "Create a listing"),
        ("myads", "View my listings"),
        ("search", "Search approved listings"),
        ("support", "Contact Aryashop support"),
        ("language", "Change interface language"),
        ("panel", "Open the admin dashboard"),
        ("pending", "Review pending listings"),
        ("addchannel", "Add a publishing channel"),
        ("removechannel", "Remove a publishing channel"),
        ("setrole", "Assign a team role"),
    ]
    return [BotCommand(command=command, description=description) for command, description in items]


async def configure_bot_commands(bot: Bot, db) -> None:
    """Register Telegram's native command menu, in Persian and English."""
    await bot.set_my_commands(
        public_commands("en"),
        scope=BotCommandScopeDefault(),
    )
    for language in LANGUAGES:
        if language == "en":
            continue
        await bot.set_my_commands(
            public_commands(language),
            scope=BotCommandScopeDefault(),
            language_code=language,
        )

    # Staff get a richer command list in Telegram's menu button.
    staff_ids = set(settings.owner_id_set)
    rows = await db.fetch(
        "SELECT user_id FROM roles WHERE role IN ('admin', 'moderator', 'channel_manager')"
    )
    staff_ids.update(row["user_id"] for row in rows)
    for staff_id in staff_ids:
        try:
            await bot.set_my_commands(
                staff_commands(),
                scope=BotCommandScopeChat(chat_id=staff_id),
            )
        except Exception:
            logging.exception("Could not set command menu for staff user %s", staff_id)


async def expiry_worker(bot: Bot, db) -> None:
    while True:
        try:
            due_publications = await expire_due_ads(db)
            for publication in due_publications:
                try:
                    await bot.delete_message(
                        chat_id=publication["channel_id"],
                        message_id=publication["message_id"],
                    )
                except Exception:
                    logging.exception(
                        "Could not remove expired ad post %s from %s",
                        publication["message_id"],
                        publication["channel_id"],
                    )
        except Exception:
            logging.exception("Ad expiry worker failed")
        await asyncio.sleep(60)


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    bot = Bot(token=settings.bot_token)
    db = await create_pool(settings.database_url)
    dp = Dispatcher(storage=MemoryStorage())

    try:
        await configure_bot_commands(bot, db)
    except Exception:
        logging.exception("Could not configure Telegram command menu")

    async def notify_first_start(user) -> None:
        username = f"@{user.username}" if user.username else "بدون یوزرنیم"
        display_name = " ".join(
            part for part in (user.first_name, user.last_name) if part
        ) or "نام ثبت نشده"
        notice = (
            "🚀 <b>اولین Start ثبت‌شده برای کاربر</b>\n"
            f"👤 نام: {html.escape(display_name)}\n"
            f"🔗 یوزرنیم: {__import__('html').escape(username)}\n"
            f"🆔 شناسه: <code>{user.id}</code>\n"
            f"🌐 زبان تلگرام: {html.escape(user.language_code or 'نامشخص')}"
        )
        for owner_id in settings.owner_id_set:
            try:
                await bot.send_message(owner_id, notice, parse_mode="HTML")
            except Exception:
                logging.debug("Could not send first-start notice to owner %s", owner_id)

    @dp.update.middleware()
    async def inject_db(handler, event, data):
        data["db"] = db
        # The dispatcher update middleware receives an Update wrapper, not
        # the inner Message/CallbackQuery. Unwrap it before reading sender data.
        update_event = unwrap_update_event(event)
        user = getattr(update_event, "from_user", None)
        interaction = classify_interaction(update_event) if update_event else None
        if user and interaction:
            category, action, details, is_start = interaction
            try:
                _, first_start = await record_user_interaction(
                    db,
                    user.id,
                    user.username,
                    user.first_name,
                    user.last_name,
                    user.language_code,
                    category,
                    action,
                    details,
                    is_start=is_start,
                )
                if first_start:
                    asyncio.create_task(notify_first_start(user))
            except Exception:
                # Telemetry must never prevent the actual bot interaction.
                logging.exception("Could not record interaction for user %s", user.id)
        # Private bot access is gated by Telegram's own Share Contact button.
        # Only the verification timestamp is persisted; the phone number is never stored.
        if user and isinstance(update_event, Message) and update_event.chat.type == "private":
            if await is_user_blocked(db, user.id):
                await update_event.answer("⛔ دسترسی این حساب به آریاشاپ محدود شده است.")
                return None
            if update_event.contact is not None:
                if update_event.contact.user_id != user.id:
                    language = await get_user_language(db, user.id)
                    await update_event.answer(
                        PHONE_MESSAGES.get(language, PHONE_MESSAGES["en"])["mismatch"],
                        reply_markup=phone_request_keyboard(language),
                    )
                    return None
                await mark_phone_verified(db, user.id)
                language = await get_user_language(db, user.id)
                await update_event.answer(
                    PHONE_MESSAGES.get(language, PHONE_MESSAGES["en"])["verified"],
                    reply_markup=ReplyKeyboardRemove(),
                )
                await start.send_home(update_event, db, user.id)
                return None
            if not await is_phone_verified(db, user.id):
                language = await get_user_language(db, user.id)
                await update_event.answer(
                    PHONE_MESSAGES.get(language, PHONE_MESSAGES["en"])["prompt"],
                    parse_mode="HTML",
                    reply_markup=phone_request_keyboard(language),
                )
                return None
        elif user and isinstance(update_event, CallbackQuery):
            chat = update_event.message.chat if update_event.message else None
            if chat and chat.type == "private":
                if await is_user_blocked(db, user.id):
                    await update_event.answer("⛔ دسترسی این حساب محدود شده است.", show_alert=True)
                    return None
                if not await is_phone_verified(db, user.id):
                    await update_event.answer("ابتدا تأیید شماره را انجام بده.", show_alert=True)
                    language = await get_user_language(db, user.id)
                    await update_event.message.answer(
                        PHONE_MESSAGES.get(language, PHONE_MESSAGES["en"])["callback"],
                        reply_markup=phone_request_keyboard(language),
                    )
                    return None

        return await handler(event, data)

    dp.include_router(start.router)
    dp.include_router(ads.router)
    dp.include_router(features.router)
    dp.include_router(support.router)
    dp.include_router(admin.router)

    expiry_task = asyncio.create_task(expiry_worker(bot, db))
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        expiry_task.cancel()
        await asyncio.gather(expiry_task, return_exceptions=True)
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
