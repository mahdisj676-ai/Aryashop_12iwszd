import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from app.config import settings
from app.database import create_pool, ensure_user
from app.handlers import ads, admin, start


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
    dp.include_router(admin.router)

    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
