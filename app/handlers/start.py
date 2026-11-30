from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from app.config import settings
from app.database import (
    can_manage_channels,
    is_staff,
    get_user_language,
    set_user_language,
)
from app.i18n import t
from app.keyboards import language_keyboard, main_menu, persistent_menu

router = Router()

MENU_BUTTONS = {
    "🛍 مشاهده آگهی‌ها",
    "➕ ثبت آگهی",
    "📦 آگهی‌های من",
    "🔎 جست‌وجو",
    "💬 پشتیبانی",
    "🌐 تغییر زبان",
    "💎 راهنما و قوانین",
    "👑 پنل مدیریت",
    "🛍 Browse listings",
    "➕ Create listing",
    "📦 My listings",
    "🔎 Search",
    "💬 Support",
    "🌐 Language",
    "💎 Help & rules",
    "👑 Admin panel",
}


async def send_home(message: Message, db, user_id: int) -> None:
    language = await get_user_language(db, user_id)
    is_admin = (
        await can_manage_channels(db, user_id, settings.owner_id_set)
        or await is_staff(db, user_id, settings.owner_id_set)
    )
    await message.answer(
        f"{t(language, 'welcome')}\n\n<i>{t(language, 'tagline')}</i>",
        parse_mode="HTML",
        reply_markup=persistent_menu(is_admin, language),
    )


@router.message(CommandStart())
async def start_handler(message: Message, state: FSMContext, db) -> None:
    await state.clear()
    await send_home(message, db, message.from_user.id)


@router.message(F.text.in_(MENU_BUTTONS))
async def persistent_menu_handler(message: Message, state: FSMContext, db) -> None:
    """Handle permanent reply-keyboard taps before FSM text handlers in other routers."""
    label = (message.text or "").strip()
    await state.clear()
    language = await get_user_language(db, message.from_user.id)

    if label in {"🪄 ثبت آگهی", "➕ ثبت آگهی", "➕ Create listing", "🪄 Create listing"}:
        from app.handlers.ads import begin_ad
        await begin_ad(message, state, db)
        return

    if label in {"🛍 مشاهده آگهی‌ها", "🛍 Browse listings"}:
        from app.handlers.ads import show_latest_ads
        await show_latest_ads(message, db, language)
        return

    if label in {"🔎 جست‌وجو", "🔎 Search"}:
        from app.handlers.ads import begin_search
        await begin_search(message, state, db)
        return

    if label in {"📦 آگهی‌های من", "📦 My listings"}:
        from app.handlers.ads import send_my_ads
        await send_my_ads(message, message.from_user.id, db)
        return

    if label in {"💬 پشتیبانی", "💬 Support"}:
        from app.handlers.support import begin_support
        await begin_support(message, state, language)
        return

    if label in {"🌐 تغییر زبان", "🌐 Language"}:
        await message.answer(
            t(language, "choose_language"),
            reply_markup=language_keyboard(),
        )
        return

    if label in {"💎 راهنما و قوانین", "💎 Help & rules"}:
        await message.answer(
            f"💎 <b>Aryashop · Help & safety</b>\n\n{t(language, 'help_text')}",
            parse_mode="HTML",
        )
        return

    if label in {"👑 پنل مدیریت", "👑 Admin panel"}:
        from app.handlers.admin import show_admin_home
        await show_admin_home(message, db, message.from_user.id)


@router.message(Command("language"))
async def language_command(message: Message, db) -> None:
    language = await get_user_language(db, message.from_user.id)
    await message.answer(t(language, "choose_language"), reply_markup=language_keyboard())


@router.callback_query(F.data == "menu:language")
async def language_menu(callback: CallbackQuery, db) -> None:
    language = await get_user_language(db, callback.from_user.id)
    await callback.answer()
    await callback.message.answer(
        t(language, "choose_language"),
        reply_markup=language_keyboard(),
    )


@router.callback_query(F.data.startswith("lang:"))
async def choose_language(callback: CallbackQuery, db) -> None:
    language = callback.data.split(":", 1)[1]
    if language not in {"fa", "en"}:
        await callback.answer("Invalid language.", show_alert=True)
        return
    await set_user_language(db, callback.from_user.id, language)
    await callback.answer("Language saved.")
    await send_home(callback.message, db, callback.from_user.id)


@router.callback_query(F.data == "menu:help")
async def help_menu(callback: CallbackQuery, db) -> None:
    language = await get_user_language(db, callback.from_user.id)
    await callback.answer()
    await callback.message.answer(
        f"💎 <b>Aryashop · Help & safety</b>\n\n{t(language, 'help_text')}",
        parse_mode="HTML",
        reply_markup=persistent_menu(False, language),
    )


@router.message(Command("admin", "panel"))
async def admin_command(message: Message, db) -> None:
    from app.handlers.admin import show_admin_home
    await show_admin_home(message, db, message.from_user.id)
