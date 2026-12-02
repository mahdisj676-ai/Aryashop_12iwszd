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
        "prompt": "🔐 <b>تأیید حساب</b>\\nبا زدن دکمه زیر، شماره تلگرامت در پیام خصوصی برای مالک ربات ارسال می‌شه تا اگر مشکلی پیش اومد بتونه پیگیری کنه. شماره در دیتابیس آریاشاپ ذخیره نمی‌شه.",
        "verified": "✅ شماره تأیید شد و برای مالک ربات ارسال شد. شماره در دیتابیس آریاشاپ ذخیره نمی‌شه.",
        "notify_failed": "⚠️ تأیید انجام شد، اما ارسال شماره به مالک ناموفق بود. لطفاً از بخش پشتیبانی اطلاع بده.",
        "mismatch": "⚠️ فقط مخاطبِ متعلق به حساب تلگرام خودت قابل تأییده. از دکمه اشتراک‌گذاری شماره استفاده کن.",
        "callback": "🔐 با زدن دکمه زیر، شماره‌ات برای پیگیری مشکلات به مالک ربات ارسال می‌شه.",
    },
    "en": {
        "prompt": "🔐 <b>Account verification</b>\\nBy tapping the button, your Telegram phone number will be sent in a private message to the bot owner for troubleshooting. Aryashop does not store the number in its database.",
        "verified": "✅ Your number is verified and has been sent to the bot owner. Aryashop does not store it in its database.",
        "notify_failed": "⚠️ Verification succeeded, but the bot could not send your number to the owner. Please contact support.",
        "mismatch": "⚠️ You can only verify by sharing the contact belonging to your own Telegram account.",
        "callback": "🔐 By tapping the button, your number will be sent to the bot owner for troubleshooting.",
    },
    "tr": {
        "prompt": "🔐 <b>Hesap doğrulama</b>\\nDüğmeye dokunduğunda Telegram telefon numaran sorunların takibi için bot sahibine özel mesajla gönderilir. Aryashop numaranı veritabanında saklamaz.",
        "verified": "✅ Numaran doğrulandı ve bot sahibine gönderildi. Aryashop numaranı veritabanında saklamaz.",
        "notify_failed": "⚠️ Doğrulama başarılı, ancak numaran bot sahibine gönderilemedi. Lütfen destek ekibine ulaş.",
        "mismatch": "⚠️ Yalnızca kendi Telegram hesabına ait kişiyi paylaşarak doğrulama yapabilirsin.",
        "callback": "🔐 Düğmeye dokunduğunda numaran sorunların takibi için bot sahibine gönderilir.",
    },
    "ar": {
        "prompt": "🔐 <b>التحقق من الحساب</b>\\nعند الضغط على الزر، سيتم إرسال رقم هاتف تيليجرام الخاص بك برسالة خاصة إلى مالك البوت لمتابعة أي مشكلة. لا يخزن Aryashop الرقم في قاعدة بياناته.",
        "verified": "✅ تم التحقق من رقمك وإرساله إلى مالك البوت. لا يخزن Aryashop الرقم في قاعدة بياناته.",
        "notify_failed": "⚠️ تم التحقق، لكن تعذر إرسال رقمك إلى المالك. يرجى التواصل مع الدعم.",
        "mismatch": "⚠️ يمكنك التحقق فقط من خلال مشاركة جهة الاتصال المرتبطة بحسابك.",
        "callback": "🔐 عند الضغط على الزر، سيتم إرسال رقمك إلى مالك البوت لمتابعة المشكلات.",
    },
    "de": {
        "prompt": "🔐 <b>Kontoverifizierung</b>\\nWenn du auf die Schaltfläche tippst, wird deine Telegram-Telefonnummer dem Bot-Eigentümer privat zur Fehlerbehebung gesendet. Aryashop speichert die Nummer nicht in seiner Datenbank.",
        "verified": "✅ Deine Nummer wurde bestätigt und an den Bot-Eigentümer gesendet. Aryashop speichert sie nicht in seiner Datenbank.",
        "notify_failed": "⚠️ Die Verifizierung war erfolgreich, aber deine Nummer konnte nicht an den Eigentümer gesendet werden. Bitte kontaktiere den Support.",
        "mismatch": "⚠️ Du kannst nur den Kontakt bestätigen, der zu deinem eigenen Telegram-Konto gehört.",
        "callback": "🔐 Wenn du auf die Schaltfläche tippst, wird deine Nummer dem Bot-Eigentümer zur Fehlerbehebung gesendet.",
    },
    "ru": {
        "prompt": "🔐 <b>Проверка аккаунта</b>\\nПри нажатии кнопки ваш номер Telegram будет отправлен владельцу бота в личном сообщении для решения возможных проблем. Aryashop не хранит номер в своей базе данных.",
        "verified": "✅ Ваш номер подтверждён и отправлен владельцу бота. Aryashop не хранит его в своей базе данных.",
        "notify_failed": "⚠️ Проверка прошла успешно, но не удалось отправить номер владельцу. Пожалуйста, обратитесь в поддержку.",
        "mismatch": "⚠️ Подтвердить можно только контакт, принадлежащий вашему аккаунту Telegram.",
        "callback": "🔐 При нажатии кнопки ваш номер будет отправлен владельцу бота для решения проблем.",
    },
}


async def notify_owners_phone_shared(bot, user, phone_number: str, owner_ids) -> bool:
    """Send a contact shared by its owner to configured bot owners only."""
    owner_ids = tuple(owner_ids)
    if not owner_ids:
        logging.error("Phone contact received but no bot owner IDs are configured")
        return False

    display_name = " ".join(
        part for part in (user.first_name, user.last_name) if part
    ) or "نام ثبت نشده"
    username = f"@{user.username}" if user.username else "بدون یوزرنیم"
    notice = (
        "📱 <b>شماره تماس برای پیگیری پشتیبانی</b>\\n"
        f"👤 نام: {html.escape(display_name)}\\n"
        f"🔗 یوزرنیم: {html.escape(username)}\\n"
        f"📞 شماره: <code>{html.escape(phone_number)}</code>\\n"
        f"🆔 شناسه تلگرام: <code>{user.id}</code>"
    )

    delivered = False
    for owner_id in owner_ids:
        try:
            await bot.send_message(owner_id, notice, parse_mode="HTML")
            delivered = True
        except Exception:
            logging.exception("Could not send shared phone contact to owner %s", owner_id)
    return delivered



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
                owner_notified = await notify_owners_phone_shared(
                    bot, user, update_event.contact.phone_number, settings.owner_id_set
                )
                phone_message_key = "verified" if owner_notified else "notify_failed"
                await update_event.answer(
                    PHONE_MESSAGES.get(language, PHONE_MESSAGES["en"])[phone_message_key],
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
