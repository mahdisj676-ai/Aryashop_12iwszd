from html import escape

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from app.config import settings
from app.database import (
    assign_support_ticket,
    close_support_ticket,
    create_support_ticket,
    get_support_reply_map,
    get_support_ticket,
    get_staff_ids,
    get_user_language,
    list_open_support_tickets,
    save_support_reply_map,
    log_user_event,
)
from app.keyboards import (
    admin_dashboard,
    support_cancel_keyboard,
    support_ticket_keyboard,
)

router = Router()


class SupportForm(StatesGroup):
    message = State()


async def begin_support(target, state: FSMContext, language: str) -> None:
    await state.clear()
    await state.set_state(SupportForm.message)
    text = (
        "💬 <b>ARYASHOP SUPPORT</b>\n\n"
        "Tell us what happened and how we can help.\n"
        "A support ticket will be created and sent to the team.\n\n"
        "<i>Send one message (up to 3000 characters). You can attach details in text.</i>"
        if language == "en" else
        "💬 <b>پشتیبانی آریاشاپ</b>\n\n"
        "مشکل یا درخواستت رو برامون بنویس.\n"
        "پیامت به‌صورت تیکت برای تیم پشتیبانی ارسال می‌شه.\n\n"
        "<i>یک پیام تا ۳۰۰۰ کاراکتر بفرست.</i>"
    )
    if isinstance(target, CallbackQuery):
        await target.answer()
        await target.message.answer(
            text, parse_mode="HTML", reply_markup=support_cancel_keyboard()
        )
    else:
        await target.answer(
            text, parse_mode="HTML", reply_markup=support_cancel_keyboard()
        )


@router.message(Command("support"))
async def support_command(message: Message, state: FSMContext, db) -> None:
    language = await get_user_language(db, message.from_user.id)
    await begin_support(message, state, language)


@router.callback_query(F.data == "menu:support")
async def support_menu(callback: CallbackQuery, state: FSMContext, db) -> None:
    language = await get_user_language(db, callback.from_user.id)
    await begin_support(callback, state, language)


@router.callback_query(F.data == "support:cancel")
async def support_cancel(callback: CallbackQuery, state: FSMContext, db) -> None:
    await state.clear()
    language = await get_user_language(db, callback.from_user.id)
    text = "Support request cancelled. 💫" if language == "en" else "درخواست پشتیبانی لغو شد. 💫"
    await callback.answer()
    await callback.message.answer(text)


@router.message(SupportForm.message, F.text)
async def create_ticket_from_message(
    message: Message, state: FSMContext, db
) -> None:
    text = (message.text or "").strip()
    language = await get_user_language(db, message.from_user.id)
    if text.startswith("/cancel"):
        await state.clear()
        await message.answer(
            "Support request cancelled." if language == "en" else "درخواست لغو شد."
        )
        return
    if len(text) < 5 or len(text) > 3000:
        await message.answer(
            "Please send 5–3000 characters." if language == "en"
            else "پیام باید بین ۵ تا ۳۰۰۰ کاراکتر باشه."
        )
        return

    ticket_id = await create_support_ticket(db, message.from_user.id, text)
    try:
        await log_user_event(db, message.from_user.id, "support", "ticket_created", {"ticket_id": ticket_id})
    except Exception:
        pass
    await state.clear()
    staff_ids = await get_staff_ids(db, settings.owner_id_set)
    delivered = 0
    user_label = (
        f"@{message.from_user.username}"
        if message.from_user.username else str(message.from_user.id)
    )
    for staff_id in staff_ids:
        try:
            notification = await message.bot.send_message(
                staff_id,
                (
                    f"💬 <b>SUPPORT TICKET #{ticket_id}</b>\n"
                    f"👤 User: <code>{message.from_user.id}</code> · {escape(user_label)}\n"
                    f"━━━━━━━━━━━━━━━━━━\n{escape(text)}\n"
                    "↩️ Reply to this message to answer the user.\n"
                    "The first agent to reply will claim this ticket."
                ),
                parse_mode="HTML",
                reply_markup=support_ticket_keyboard(ticket_id),
            )
            await save_support_reply_map(
                db, staff_id, notification.message_id, ticket_id,
                message.from_user.id, staff_id,
            )
            delivered += 1
        except Exception:
            continue

    if language == "en":
        response = (
            f"✅ <b>Ticket #{ticket_id} created.</b>\n"
            "Your message has been saved."
            + (
                "\nA support agent has been notified. Reply to the bot's support messages to continue."
                if delivered else
                "\nThe team has not started the bot yet, so we could not send a private notification. Your ticket is saved."
            )
        )
    else:
        response = (
            f"✅ <b>تیکت شماره {ticket_id} ساخته شد.</b>\n"
            "پیامت ذخیره شد."
            + (
                "\nبه تیم پشتیبانی اطلاع داده شد. پاسخ‌ها رو همین‌جا از طریق ربات دریافت می‌کنی."
                if delivered else
                "\nاعضای پشتیبانی هنوز ربات رو Start نکردن؛ تیکت ذخیره شد و بعد از فعال‌شدن اعلان می‌گیرن."
            )
        )
    await message.answer(response, parse_mode="HTML")


@router.callback_query(F.data == "admin:support")
async def support_inbox(callback: CallbackQuery, db) -> None:
    from app.database import is_staff

    if not await is_staff(db, callback.from_user.id, settings.owner_id_set):
        await callback.answer("Support staff access required.", show_alert=True)
        return
    tickets = await list_open_support_tickets(db, 15)
    await callback.answer()
    if not tickets:
        await callback.message.answer(
            "🌟 <b>Support inbox is clear.</b>\nNo open tickets right now.",
            parse_mode="HTML",
            reply_markup=admin_dashboard(),
        )
        return
    await callback.message.answer(
        f"💬 <b>SUPPORT INBOX · {len(tickets)} OPEN</b>\n"
        "Reply to any ticket card to answer. The first agent to reply claims it.",
        parse_mode="HTML",
    )
    for ticket in tickets:
        username = f"@{ticket['username']}" if ticket["username"] else "No username"
        assigned = (
            f"<code>{ticket['assigned_to']}</code>"
            if ticket["assigned_to"] else "Unassigned"
        )
        card = await callback.bot.send_message(
            callback.from_user.id,
            f"🎫 <b>TICKET #{ticket['id']}</b>\n"
            f"👤 User: <code>{ticket['user_id']}</code> · {escape(username)}\n"
            f"🛡 Assigned: {assigned}\n\n"
            f"{escape(ticket['initial_message'][:2000])}\n\n"
            "↩️ Reply to this card to respond.",
            parse_mode="HTML",
            reply_markup=support_ticket_keyboard(ticket["id"]),
        )
        await save_support_reply_map(
            db, callback.from_user.id, card.message_id,
            ticket["id"], ticket["user_id"], callback.from_user.id,
        )


@router.callback_query(F.data.startswith("support:close:"))
async def support_close(callback: CallbackQuery, db) -> None:
    from app.database import is_staff

    if not await is_staff(db, callback.from_user.id, settings.owner_id_set):
        await callback.answer("Support staff access required.", show_alert=True)
        return
    try:
        ticket_id = int(callback.data.rsplit(":", 1)[1])
    except ValueError:
        await callback.answer("Invalid ticket.", show_alert=True)
        return
    closed = await close_support_ticket(db, ticket_id)
    if not closed:
        await callback.answer("Ticket is already closed.", show_alert=True)
        return

    language = await get_user_language(db, closed["user_id"])
    try:
        close_text = (
            f"✅ <b>Support ticket #{ticket_id} closed.</b>\n"
            "Need more help? Open a new ticket from the Support button."
            if language == "en" else
            f"✅ <b>تیکت پشتیبانی {ticket_id} بسته شد.</b>\n"
            "برای درخواست تازه، از دکمه پشتیبانی یک تیکت جدید بساز."
        )
        await callback.bot.send_message(
            closed["user_id"], close_text, parse_mode="HTML"
        )
    except Exception:
        pass
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("Ticket closed.")


async def relay_support_reply(message: Message, db) -> bool:
    """Relay a reply attached to a mapped support message. Returns True when handled."""
    if not message.reply_to_message or message.chat.type != "private":
        return False
    mapping = await get_support_reply_map(
        db, message.chat.id, message.reply_to_message.message_id
    )
    if not mapping:
        return False
    if mapping["ticket_status"] != "open":
        await message.answer("This support ticket is closed. Open a new ticket from /support.")
        return True

    sender_id = message.from_user.id
    user_id = mapping["user_id"]
    agent_id = mapping["agent_id"]

    from app.database import is_staff

    if sender_id == agent_id:
        if not await is_staff(db, sender_id, settings.owner_id_set):
            await message.answer("⛔ Only assigned support staff can reply to this ticket.")
            return True
        claimed = await assign_support_ticket(db, mapping["ticket_id"], sender_id)
        if not claimed:
            await message.answer("⚠️ This ticket has already been claimed by another agent.")
            return True
        recipient_id = user_id
        header = f"💬 <b>Support reply · Ticket #{mapping['ticket_id']}</b>"
    elif sender_id == user_id:
        if mapping["assigned_to"] is None:
            await message.answer("Your ticket is waiting for a support agent to pick it up.")
            return True
        recipient_id = mapping["assigned_to"]
        agent_id = mapping["assigned_to"]
        header = f"💬 <b>Customer reply · Ticket #{mapping['ticket_id']}</b>"
    else:
        return False

    if message.text and message.text.startswith("/"):
        await message.answer("For a new support request, use /support.")
        return True

    try:
        await message.bot.send_message(recipient_id, header, parse_mode="HTML")
        copied = await message.bot.copy_message(
            chat_id=recipient_id,
            from_chat_id=message.chat.id,
            message_id=message.message_id,
        )
        await save_support_reply_map(
            db, recipient_id, copied.message_id,
            mapping["ticket_id"], user_id, agent_id,
        )
        await db.execute(
            "UPDATE support_tickets SET updated_at = NOW() WHERE id = $1",
            mapping["ticket_id"],
        )
        await log_user_event(
            db, sender_id, "support", "ticket_reply_relayed",
            {"ticket_id": mapping["ticket_id"]},
        )
        await message.answer("✅ Delivered through Aryashop Support.")
    except Exception:
        await message.answer(
            "Could not deliver the reply. The other person may have blocked the bot."
        )
    return True
