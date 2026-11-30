from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

router = Router()


@router.message(CommandStart())
async def start_handler(message: Message) -> None:
    await message.answer(
        "به Aryashop خوش آمدی!\n"
        "برای ثبت آگهی دستور /newad را بفرست.\n"
        "راهنمای مدیران: /help_admin"
    )
