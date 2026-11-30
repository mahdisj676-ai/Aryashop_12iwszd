from html import escape

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from app.config import settings
from app.database import (
    create_ad,
    create_report,
    decode_media_items,
    get_ad,
    get_staff_ids,
    get_user_ads,
    get_user_language,
)
from app.i18n import t
from app.keyboards import main_menu, media_step_keyboard, moderation_keyboard
from app.media import send_media_items

router = Router()

BLOCKED_TERMS = (
    "password", "login code", "recovery code", "session string",
    "رمز عبور", "کد ورود", "کد تایید", "کد تأیید", "سشن"
)
MAX_MEDIA_ITEMS = 10


class AdForm(StatesGroup):
    body = State()
    media = State()
    contact = State()


async def begin_ad(message: Message, state: FSMContext, db) -> None:
    await state.clear()
    await state.set_state(AdForm.body)
    language = await get_user_language(db, message.from_user.id)
    prompt = (
        "🪄 <b>NEW LISTING · 1/3</b>\n\n"
        "✍️ Send your listing text (10–3000 characters).\n"
        "Add the title, price, location and useful details.\n\n"
        "🔒 Never include passwords, login codes or private credentials."
        if language == "en" else
        "🪄 <b>ثبت آگهی جدید · مرحله ۱ از ۳</b>\n\n"
        "✍️ متن آگهی رو بفرست (۱۰ تا ۳۰۰۰ کاراکتر).\n"
        "عنوان، قیمت، موقعیت و توضیحات کاربردی رو بنویس.\n\n"
        "🔒 رمز، کد ورود یا اطلاعات خصوصی رو منتشر نکن."
    )
    await message.answer(prompt, parse_mode="HTML")


@router.message(Command("newad"))
async def new_ad(message: Message, state: FSMContext, db) -> None:
    await begin_ad(message, state, db)


@router.callback_query(F.data == "menu:newad")
async def menu_new_ad(callback: CallbackQuery, state: FSMContext, db) -> None:
    await callback.answer()
    await begin_ad(callback.message, state, db)


@router.message(Command("cancel"))
async def cancel_ad(message: Message, state: FSMContext, db) -> None:
    await state.clear()
    language = await get_user_language(db, message.from_user.id)
    await message.answer(
        "Operation cancelled. 💫" if language == "en" else "عملیات لغو شد. 💫",
        reply_markup=main_menu(),
    )


@router.message(AdForm.body, F.text)
async def ad_body(message: Message, state: FSMContext, db) -> None:
    body = message.text.strip()
    language = await get_user_language(db, message.from_user.id)
    if len(body) < 10 or len(body) > 3000:
        await message.answer(
            "Text must be 10–3000 characters." if language == "en"
            else "متن باید بین ۱۰ تا ۳۰۰۰ کاراکتر باشه."
        )
        return
    lowered = body.casefold()
    if any(term in lowered for term in BLOCKED_TERMS):
        await state.clear()
        await message.answer(
            "This listing was stopped because it may contain credentials or login information."
            if language == "en" else
            "این آگهی به‌دلیل احتمال وجود اطلاعات ورود یا رمز متوقف شد."
        )
        return

    await state.update_data(body=body, media_items=[])
    await state.set_state(AdForm.media)
    text = (
        "📸 <b>NEW LISTING · 2/3</b>\n\nSend up to 10 photos, videos, documents, animations or audio files.\nWhen finished, tap <b>Finish media</b>."
        if language == "en" else
        "📸 <b>ثبت آگهی · مرحله ۲ از ۳</b>\n\nتا ۱۰ عکس، ویدئو، فایل، گیف یا فایل صوتی بفرست.\nوقتی تموم شد، روی <b>پایان فایل‌ها</b> بزن."
    )
    prompt = await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=media_step_keyboard(False),
    )
    await state.update_data(media_prompt_message_id=prompt.message_id)


@router.message(AdForm.media, F.photo | F.video | F.document | F.animation | F.audio | F.voice)
async def ad_media(message: Message, state: FSMContext, db) -> None:
    data = await state.get_data()
    items = list(data.get("media_items", []))
    if len(items) >= MAX_MEDIA_ITEMS:
        await message.answer("Media limit reached (10 files). Tap Finish media.")
        return

    if message.photo:
        item = {"type": "photo", "file_id": message.photo[-1].file_id}
    elif message.video:
        item = {"type": "video", "file_id": message.video.file_id}
    elif message.document:
        item = {"type": "document", "file_id": message.document.file_id}
    elif message.animation:
        item = {"type": "animation", "file_id": message.animation.file_id}
    elif message.audio:
        item = {"type": "audio", "file_id": message.audio.file_id}
    else:
        item = {"type": "voice", "file_id": message.voice.file_id}

    items.append(item)
    await state.update_data(media_items=items)
    language = await get_user_language(db, message.from_user.id)
    prompt_id = data.get("media_prompt_message_id")
    prompt_text = (
        f"📸 <b>MEDIA ADDED · {len(items)}/{MAX_MEDIA_ITEMS}</b>\n\nSend more files or tap <b>Finish media</b>."
        if language == "en" else
        f"📸 <b>فایل اضافه شد · {len(items)}/{MAX_MEDIA_ITEMS}</b>\n\nفایل‌های بعدی رو بفرست یا روی <b>پایان فایل‌ها</b> بزن."
    )
    try:
        if prompt_id:
            await message.bot.edit_message_text(
                prompt_text,
                chat_id=message.chat.id,
                message_id=prompt_id,
                parse_mode="HTML",
                reply_markup=media_step_keyboard(True),
            )
        else:
            prompt = await message.answer(
                prompt_text, parse_mode="HTML", reply_markup=media_step_keyboard(True)
            )
            await state.update_data(media_prompt_message_id=prompt.message_id)
    except Exception:
        prompt = await message.answer(
            prompt_text, parse_mode="HTML", reply_markup=media_step_keyboard(True)
        )
        await state.update_data(media_prompt_message_id=prompt.message_id)


async def proceed_to_contact(callback: CallbackQuery, state: FSMContext, db) -> None:
    data = await state.get_data()
    language = await get_user_language(db, callback.from_user.id)
    if not data.get("body"):
        await callback.answer("No active listing.", show_alert=True)
        return
    await state.set_state(AdForm.contact)
    prompt = (
        "💬 <b>NEW LISTING · 3/3</b>\n\nSend a public Telegram username (for example @yourname), or tap Skip."
        if language == "en" else
        "💬 <b>ثبت آگهی · مرحله ۳ از ۳</b>\n\nنام کاربری عمومی تلگرام رو بفرست (مثلاً @yourname) یا «رد کردن» رو بزن."
    )
    try:
        await callback.message.edit_text(prompt, parse_mode="HTML")
    except Exception:
        await callback.message.answer(prompt, parse_mode="HTML")
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    await callback.message.answer(
        "Choose an option:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⏭ Skip contact", callback_data="adcontact:skip", style="primary")],
            [InlineKeyboardButton(text="✖️ Cancel", callback_data="admedia:cancel", style="danger")],
        ]),
    )
    await callback.answer()


@router.callback_query(F.data.in_({"admedia:done", "admedia:skip"}))
async def finish_media(callback: CallbackQuery, state: FSMContext, db) -> None:
    if await state.get_state() != AdForm.media.state:
        await callback.answer("No active media step.", show_alert=True)
        return
    await proceed_to_contact(callback, state, db)


@router.callback_query(F.data == "admedia:cancel")
async def cancel_media(callback: CallbackQuery, state: FSMContext, db) -> None:
    await state.clear()
    language = await get_user_language(db, callback.from_user.id)
    await callback.message.edit_text(
        "Listing cancelled. 💫" if language == "en" else "آگهی لغو شد. 💫"
    )
    await callback.answer()


@router.callback_query(F.data == "adcontact:skip")
async def skip_contact(callback: CallbackQuery, state: FSMContext, db) -> None:
    await save_ad(callback, state, db, None)


@router.message(AdForm.contact, F.text)
async def ad_contact(message: Message, state: FSMContext, db) -> None:
    contact = message.text.strip()
    if contact in {"/skip", "skip", "Skip", "رد کردن"}:
        await save_ad(message, state, db, None)
        return
    if not contact.startswith("@") or len(contact) < 5 or " " in contact:
        await message.answer("Send a public @username or use Skip.")
        return
    await save_ad(message, state, db, contact)


async def save_ad(event, state: FSMContext, db, contact: str | None) -> None:
    data = await state.get_data()
    user = event.from_user
    ad_id = await create_ad(
        db,
        user.id,
        data["body"],
        data.get("media_items", []),
        contact,
    )
    items = data.get("media_items", [])
    await state.clear()
    language = await get_user_language(db, user.id)
    target_message = event.message if isinstance(event, CallbackQuery) else event
    await target_message.answer(
        (
            f"🎉 <b>Listing #{ad_id} submitted!</b>\n"
            f"🖼 Media files: {len(items)}\n"
            "Your listing is waiting for moderator review."
            if language == "en" else
            f"🎉 <b>آگهی #{ad_id} ثبت شد!</b>\n"
            f"🖼 تعداد فایل‌ها: {len(items)}\n"
            "آگهی در صف بررسی مدیر قرار گرفت."
        ),
        parse_mode="HTML",
    )

    staff_ids = await get_staff_ids(db, settings.owner_id_set)
    for staff_id in staff_ids:
        try:
            if items:
                await send_media_items(event.bot, staff_id, items)
            await event.bot.send_message(
                staff_id,
                f"🆕 <b>New listing #{ad_id}</b>\n\n{escape(data['body'][:3000])}\n\nMedia: {len(items)}",
                parse_mode="HTML",
                reply_markup=moderation_keyboard(ad_id),
            )
        except Exception:
            continue


@router.callback_query(F.data == "menu:myads")
async def my_ads(callback: CallbackQuery, db) -> None:
    rows = await get_user_ads(db, callback.from_user.id)
    language = await get_user_language(db, callback.from_user.id)
    await callback.answer()
    if not rows:
        await callback.message.answer(
            t(language, "no_ads"),
            reply_markup=main_menu(),
        )
        return
    labels = {
        "pending": "🕒 Pending" if language == "en" else "🕒 در انتظار",
        "approved": "✅ Approved" if language == "en" else "✅ تأییدشده",
        "rejected": "⛔ Rejected" if language == "en" else "⛔ ردشده",
        "expired": "⌛ Expired" if language == "en" else "⌛ منقضی",
    }
    lines = [
        f"📦 <b>#{row['id']}</b> · {labels.get(row['status'], row['status'])}\n{row['body'][:100]}"
        for row in rows
    ]
    title = "YOUR LISTINGS" if language == "en" else "آگهی‌های شما"
    await callback.message.answer(
        f"✨ <b>{title}</b>\n\n" + "\n\n".join(lines),
        parse_mode="HTML",
        reply_markup=main_menu(),
    )


@router.callback_query(F.data.startswith("contact:ad:"))
async def contact_advertiser(callback: CallbackQuery, db) -> None:
    try:
        ad_id = int(callback.data.rsplit(":", 1)[1])
    except ValueError:
        await callback.answer("Invalid listing.", show_alert=True)
        return
    ad = await get_ad(db, ad_id)
    if not ad or ad["status"] != "approved":
        await callback.answer("This listing is unavailable.", show_alert=True)
        return
    if ad["user_id"] == callback.from_user.id:
        await callback.answer("This is your own listing.", show_alert=True)
        return
    sender_name = callback.from_user.username
    sender_label = f"@{sender_name}" if sender_name else f"Telegram user {callback.from_user.id}"
    try:
        await callback.bot.send_message(
            ad["user_id"],
            f"💬 A user is interested in your Aryashop listing #{ad_id}.\n"
            f"Contact: {sender_label}\nReply to this bot message to send a response.",
        )
        await callback.answer("The advertiser has been notified.")
    except Exception:
        await callback.answer(
            "The advertiser must start the bot before private contact can be relayed.",
            show_alert=True,
        )


@router.callback_query(F.data.startswith("report:ad:"))
async def report_listing(callback: CallbackQuery, db) -> None:
    try:
        ad_id = int(callback.data.rsplit(":", 1)[1])
    except ValueError:
        await callback.answer("Invalid listing.", show_alert=True)
        return
    ad = await get_ad(db, ad_id)
    if not ad or ad["status"] != "approved":
        await callback.answer("This listing is unavailable.", show_alert=True)
        return
    if ad["user_id"] == callback.from_user.id:
        await callback.answer("You cannot report your own listing.", show_alert=True)
        return
    report_id = await create_report(db, ad_id, callback.from_user.id, "Reported from listing")
    if not report_id:
        await callback.answer("You have already reported this listing.", show_alert=True)
        return
    await callback.answer("Report sent to moderators. Thank you.", show_alert=True)
    staff_ids = await get_staff_ids(db, settings.owner_id_set)
    for staff_id in staff_ids:
        try:
            await event_bot_send_report(callback.bot, staff_id, report_id, ad_id)
        except Exception:
            continue


async def event_bot_send_report(bot, staff_id: int, report_id: int, ad_id: int) -> None:
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🚩 Open reports", callback_data="admin:reports", style="primary")
    ]])
    await bot.send_message(
        staff_id,
        f"🚩 <b>New report #{report_id}</b> for listing #{ad_id}",
        parse_mode="HTML",
        reply_markup=keyboard,
    )
