from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from app.config import settings
from app.database import (
    add_channel,
    can_manage_channels,
    get_ad,
    get_channels,
    is_staff,
    record_publication,
    set_ad_status,
    set_role,
)

router = Router()
ALLOWED_ROLES = {"admin", "moderator", "channel_manager", "user"}


@router.message(Command("help_admin"))
async def help_admin(message: Message, db) -> None:
    staff = await is_staff(db, message.from_user.id, settings.owner_id_set)
    channel_manager = await can_manage_channels(
        db, message.from_user.id, settings.owner_id_set
    )
    if not staff and not channel_manager:
        await message.answer("این بخش مخصوص مدیران است.")
        return
    await message.answer(
        "/addchannel @channel — افزودن کانال (ربات باید ادمین باشد)\n"
        "/setrole USER_ID ROLE — تعیین نقش؛ فقط مالک\n"
        "/pending — نمایش آگهی‌های در انتظار بررسی"
    )


@router.message(Command("addchannel"))
async def add_channel_handler(message: Message, db) -> None:
    if not await can_manage_channels(db, message.from_user.id, settings.owner_id_set):
        await message.answer("دسترسی کافی نداری.")
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2 or not parts[1].startswith("@"):
        await message.answer("روش استفاده: /addchannel @channel")
        return
    channel = parts[1]
    try:
        chat = await message.bot.get_chat(channel)
        member = await message.bot.get_chat_member(chat.id, message.bot.id)
        if member.status not in {"administrator", "creator"}:
            await message.answer("ربات باید در کانال دسترسی ادمین داشته باشد.")
            return
        await add_channel(db, str(chat.id), chat.title)
        await message.answer(f"کانال {chat.title or channel} اضافه شد.")
    except Exception:
        await message.answer("کانال پیدا نشد یا ربات به آن دسترسی ندارد.")


@router.message(Command("setrole"))
async def set_role_handler(message: Message, db) -> None:
    if message.from_user.id not in settings.owner_id_set:
        await message.answer("فقط مالک اصلی می‌تواند نقش‌ها را تغییر دهد.")
        return
    parts = (message.text or "").split()
    if len(parts) != 3 or not parts[1].isdigit() or parts[2] not in ALLOWED_ROLES:
        await message.answer("روش استفاده: /setrole USER_ID admin|moderator|channel_manager|user")
        return
    target_id = int(parts[1])
    await db.execute(
        "INSERT INTO users(user_id) VALUES($1) ON CONFLICT(user_id) DO NOTHING",
        target_id,
    )
    await set_role(db, target_id, parts[2])
    await message.answer("نقش کاربر به‌روزرسانی شد.")


@router.message(Command("pending"))
async def pending_handler(message: Message, db) -> None:
    if not await is_staff(db, message.from_user.id, settings.owner_id_set):
        await message.answer("دسترسی کافی نداری.")
        return
    rows = await db.fetch(
        "SELECT id, body FROM ads WHERE status = 'pending' ORDER BY created_at LIMIT 20"
    )
    if not rows:
        await message.answer("آگهی در انتظار بررسی وجود ندارد.")
        return
    from app.keyboards import moderation_keyboard
    for row in rows:
        await message.answer(
            f"آگهی #{row['id']}\n\n{row['body'][:2500]}",
            reply_markup=moderation_keyboard(row["id"]),
        )


@router.callback_query(F.data.startswith("ad:"))
async def moderate_callback(callback: CallbackQuery, db) -> None:
    if not await is_staff(db, callback.from_user.id, settings.owner_id_set):
        await callback.answer("دسترسی کافی نداری.", show_alert=True)
        return

    try:
        _, action, raw_id = callback.data.split(":")
        ad_id = int(raw_id)
    except (ValueError, AttributeError):
        await callback.answer("درخواست نامعتبر است.", show_alert=True)
        return

    status = {"approve": "approved", "reject": "rejected"}.get(action)
    if not status:
        await callback.answer("درخواست نامعتبر است.", show_alert=True)
        return

    ad = await get_ad(db, ad_id)
    if not ad or ad["status"] != "pending":
        await callback.answer("این آگهی قبلاً بررسی شده است.", show_alert=True)
        return

    channels = await get_channels(db) if status == "approved" else []
    if status == "approved" and not channels:
        await callback.answer("ابتدا حداقل یک کانال اضافه کنید.", show_alert=True)
        return

    updated = await set_ad_status(db, ad_id, status, callback.from_user.id)
    if not updated:
        await callback.answer("این آگهی قبلاً بررسی شده است.", show_alert=True)
        return

    if status == "approved":
        from html import escape

        post_text = escape(ad["body"])
        if ad["public_contact"]:
            post_text += "\n\nتماس: " + escape(ad["public_contact"])
        post_text += f"\n\nشناسه آگهی: #{ad_id}"

        for channel in channels:
            channel_id = channel["channel_id"]
            try:
                if ad["media_type"] == "photo":
                    media_message = await callback.bot.send_photo(
                        channel_id, ad["media_file_id"]
                    )
                    await record_publication(
                        db, ad_id, channel_id, media_message.message_id
                    )
                elif ad["media_type"] == "video":
                    media_message = await callback.bot.send_video(
                        channel_id, ad["media_file_id"]
                    )
                    await record_publication(
                        db, ad_id, channel_id, media_message.message_id
                    )

                text_message = await callback.bot.send_message(channel_id, post_text)
                await record_publication(
                    db, ad_id, channel_id, text_message.message_id
                )
            except Exception:
                continue

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        f"آگهی #{ad_id} {'تأیید و برای انتشار ارسال شد' if status == 'approved' else 'رد شد'}."
    )
    await callback.answer("انجام شد.")


@router.message(F.chat.type == "private")
async def fallback_private(message: Message) -> None:
    if message.text and not message.text.startswith("/"):
        await message.answer("برای ثبت آگهی /newad را بزن.")
