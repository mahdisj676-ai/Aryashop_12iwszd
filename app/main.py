import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from app.config import settings
from app.database import create_pool, ensure_user, expire_due_ads
from app.handlers import ads, admin, start, support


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
