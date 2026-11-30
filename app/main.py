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
from app.database import create_pool, ensure_user, expire_due_ads
from app.handlers import ads, admin, start, support


def public_commands(language: str = "en") -> list[BotCommand]:
    if language == "fa":
        items = [
            ("start", "نمایش منوی اصلی"),
            ("newad", "ثبت آگهی جدید"),
            ("myads", "مشاهده آگهی‌های من"),
            ("search", "جست‌وجوی آگهی‌ها"),
            ("support", "ارتباط با پشتیبانی"),
            ("language", "تغییر زبان"),
        ]
    else:
        items = [
            ("start", "Open the main menu"),
            ("newad", "Create a listing"),
            ("myads", "View my listings"),
            ("search", "Search approved listings"),
            ("support", "Contact Aryashop support"),
            ("language", "Change interface language"),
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
    await bot.set_my_commands(
        public_commands("fa"),
        scope=BotCommandScopeDefault(),
        language_code="fa",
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

    @dp.update.middleware()
    async def inject_db(handler, event, data):
        data["db"] = db
        user = getattr(event, "from_user", None)
        if user:
            await ensure_user(db, user.id, user.username)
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
