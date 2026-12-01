import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    BotCommand,
    BotCommandScopeChat,
    BotCommandScopeDefault,
)

from app.config import settings
from app.database import create_pool, expire_due_ads, record_user_interaction
from app.handlers import ads, admin, start, support
from app.i18n import LANGUAGES, t
from app.telemetry import classify_interaction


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
            "🆕 <b>کاربر جدید ربات را Start کرد</b>\n"
            f"👤 نام: {__import__('html').escape(display_name)}\n"
            f"🔗 یوزرنیم: {__import__('html').escape(username)}\n"
            f"🆔 شناسه: <code>{user.id}</code>\n"
            f"🌐 زبان تلگرام: {__import__('html').escape(user.language_code or 'نامشخص')}"
        )
        for owner_id in settings.owner_id_set:
            try:
                await bot.send_message(owner_id, notice, parse_mode="HTML")
            except Exception:
                logging.debug("Could not send first-start notice to owner %s", owner_id)

    @dp.update.middleware()
    async def inject_db(handler, event, data):
        data["db"] = db
        user = getattr(event, "from_user", None)
        interaction = classify_interaction(event)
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
        return await handler(event, data)

    dp.include_router(start.router)
    dp.include_router(ads.router)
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
