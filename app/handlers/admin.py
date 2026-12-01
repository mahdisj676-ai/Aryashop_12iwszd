from html import escape

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from app.config import settings
from app.database import (
    add_channel,
    can_manage_channels,
    close_report,
    count_users,
    count_activity,
    get_users_page,
    get_activity_page,
    find_user_for_admin,
    get_user_admin_profile,
    get_user_ads_admin,
    decode_media_items,
    get_ad,
    get_channels,
    get_dashboard_stats,
    get_open_reports,
    get_pending_ads,
    count_pending_ads,
    get_user_language,
    is_staff,
    list_team,
    record_publication,
    reopen_ad,
    remove_channel,
    set_ad_status,
    set_role,
)
from app.keyboards import (
    admin_dashboard,
    contact_keyboard,
    moderation_keyboard,
    report_keyboard,
    rejection_cancel_keyboard,
)
from app.media import send_media_items

router = Router()
ALLOWED_ROLES = {"admin", "moderator", "channel_manager", "user"}


class RejectionForm(StatesGroup):
    reason = State()


async def can_open_panel(db, user_id: int) -> bool:
    return (
        await is_staff(db, user_id, settings.owner_id_set)
        or await can_manage_channels(db, user_id, settings.owner_id_set)
    )


async def show_admin_home(target, db, user_id: int) -> None:
    if not await can_open_panel(db, user_id):
        text = "⛔ This area is for the Aryashop team."
        if isinstance(target, Message):
            await target.answer(text)
        return
    stats = await get_dashboard_stats(db)
    summary = (
        "👑 <b>ARYASHOP CONTROL CENTER</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"📦 Listings: <b>{stats['total']}</b>\n"
        f"🕒 Pending review: <b>{stats['pending']}</b>\n"
        f"✅ Published: <b>{stats['approved']}</b>\n"
        f"🚩 Open reports: <b>{stats['reports']}</b>\n"
        f"💬 Support tickets: <b>{stats['support']}</b>\n"
        f"👥 Users: <b>{stats['users']}</b>\n"
        f"📣 Active channels: <b>{stats['channels']}</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "<i>Choose a section below to manage your marketplace.</i>"
    )
    if isinstance(target, Message):
        await target.answer(summary, parse_mode="HTML", reply_markup=admin_dashboard(is_owner=user_id in settings.owner_id_set))
    elif target.message:
        await target.message.answer(summary, parse_mode="HTML", reply_markup=admin_dashboard(is_owner=user_id in settings.owner_id_set))


@router.message(Command("admin", "panel", "help_admin"))
async def admin_command(message: Message, db) -> None:
    await show_admin_home(message, db, message.from_user.id)


@router.callback_query(F.data == "admin:home")
async def admin_home_callback(callback: CallbackQuery, db) -> None:
    if not await can_open_panel(db, callback.from_user.id):
        await callback.answer("Access denied.", show_alert=True)
        return
    await callback.answer()
    await show_admin_home(callback, db, callback.from_user.id)


@router.callback_query(F.data == "admin:stats")
async def admin_stats(callback: CallbackQuery, db) -> None:
    if not await can_open_panel(db, callback.from_user.id):
        await callback.answer("Access denied.", show_alert=True)
        return
    stats = await get_dashboard_stats(db)
    text = (
        "📊 <b>MARKETPLACE ANALYTICS</b>\n\n"
        f"📦 Total listings: <b>{stats['total']}</b>\n"
        f"🕒 Awaiting review: <b>{stats['pending']}</b>\n"
        f"✅ Approved: <b>{stats['approved']}</b>\n"
        f"⛔ Rejected: <b>{stats['rejected']}</b>\n"
        f"⌛ Expired: <b>{stats['expired']}</b>\n\n"
        f"👥 Registered users: <b>{stats['users']}</b>\n"
        f"📣 Active channels: <b>{stats['channels']}</b>\n"
        f"🚩 Unresolved reports: <b>{stats['reports']}</b>"
    )
    await callback.answer()
    await callback.message.answer(text, parse_mode="HTML", reply_markup=admin_dashboard())


def admin_pending_keyboard(ad_id: int, page: int, total: int, media_count: int):
    rows = []
    if media_count:
        rows.append([InlineKeyboardButton(text="📎 Preview media", callback_data=f"admin:admedia:{ad_id}")])
    rows.extend(moderation_keyboard(ad_id).inline_keyboard)
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️ Previous", callback_data=f"admin:pending:{page-1}"))
    nav.append(InlineKeyboardButton(text=f"{page+1}/{max(total,1)}", callback_data="admin:pending:noop"))
    if page + 1 < total:
        nav.append(InlineKeyboardButton(text="Next ➡️", callback_data=f"admin:pending:{page+1}"))
    rows.append(nav)
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def render_admin_pending(target: Message, db, page: int = 0, edit: bool = False):
    total = await count_pending_ads(db)
    if total == 0:
        text = "🎉 The review queue is clear!"
        if edit:
            await target.edit_text(text, reply_markup=admin_dashboard())
        else:
            await target.answer(text, reply_markup=admin_dashboard())
        return
    page = max(0, min(page, total - 1))
    rows = await get_pending_ads(db, 1, page)
    ad = rows[0]
    items = decode_media_items(ad)
    text = (
        f"🕒 <b>PENDING LISTING · {page+1}/{total}</b>\n\n"
        f"🆕 <b>#{ad['id']}</b>\n{escape(ad['body'][:3000])}\n\n"
        f"📎 Attachments: <b>{len(items)}</b>\n"
        f"👤 Advertiser ID: <code>{ad['user_id']}</code>\n"
        f"☎️ Public contact: {escape(ad['public_contact'] or 'Not provided')}"
    )
    markup = admin_pending_keyboard(ad["id"], page, total, len(items))
    if edit:
        await target.edit_text(text, parse_mode="HTML", reply_markup=markup)
    else:
        await target.answer(text, parse_mode="HTML", reply_markup=markup)


@router.callback_query(F.data == "admin:pending")
async def admin_pending(callback: CallbackQuery, db) -> None:
    if not await is_staff(db, callback.from_user.id, settings.owner_id_set):
        await callback.answer("Moderator access required.", show_alert=True)
        return
    await callback.answer()
    await render_admin_pending(callback.message, db)


@router.callback_query(F.data.startswith("admin:pending:"))
async def admin_pending_page(callback: CallbackQuery, db) -> None:
    if not await is_staff(db, callback.from_user.id, settings.owner_id_set):
        await callback.answer("Moderator access required.", show_alert=True)
        return
    if callback.data.endswith(":noop"):
        await callback.answer()
        return
    try:
        page = int(callback.data.rsplit(":", 1)[1])
    except ValueError:
        await callback.answer("Invalid page.", show_alert=True)
        return
    await callback.answer()
    await render_admin_pending(callback.message, db, page, edit=True)


@router.callback_query(F.data.startswith("admin:admedia:"))
async def admin_ad_media(callback: CallbackQuery, db):
    if not await is_staff(db, callback.from_user.id, settings.owner_id_set):
        await callback.answer("Moderator access required.", show_alert=True)
        return
    try:
        ad_id = int(callback.data.rsplit(":", 1)[1])
    except ValueError:
        await callback.answer("Invalid listing.", show_alert=True)
        return
    ad = await get_ad(db, ad_id)
    if not ad:
        await callback.answer("Listing not found.", show_alert=True)
        return
    items = decode_media_items(ad)
    if not items:
        await callback.answer("No attachments.", show_alert=True)
        return
    await callback.answer()
    await send_media_items(callback.bot, callback.message.chat.id, items)


@router.message(Command("pending"))
async def pending_command(message: Message, db) -> None:
    if not await is_staff(db, message.from_user.id, settings.owner_id_set):
        await message.answer("⛔ Moderator access required.")
        return
    await render_admin_pending(message, db)


@router.callback_query(F.data == "admin:channels")
async def admin_channels(callback: CallbackQuery, db) -> None:
    if not await can_manage_channels(db, callback.from_user.id, settings.owner_id_set):
        await callback.answer("Channel manager access required.", show_alert=True)
        return
    channels = await get_channels(db)
    await callback.answer()
    if channels:
        body = "\n".join(
            f"📣 <b>{escape(row['title'] or 'Untitled channel')}</b> · <code>{row['channel_id']}</code>"
            for row in channels
        )
    else:
        body = "No channels have been added yet."
    await callback.message.answer(
        "📣 <b>CHANNEL MANAGER</b>\n\n"
        f"{body}\n\n"
        "➕ Add: <code>/addchannel @channel</code>\n"
        "➖ Remove: <code>/removechannel @channel</code>\n"
        "Make sure the bot is an administrator with posting permission.",
        parse_mode="HTML",
        reply_markup=admin_dashboard(),
    )


@router.message(Command("addchannel"))
async def add_channel_handler(message: Message, db) -> None:
    if not await can_manage_channels(db, message.from_user.id, settings.owner_id_set):
        await message.answer("⛔ Channel manager access required.")
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2 or not parts[1].startswith("@"):
        await message.answer("Usage: /addchannel @channel")
        return
    try:
        chat = await message.bot.get_chat(parts[1])
        member = await message.bot.get_chat_member(chat.id, message.bot.id)
        if member.status not in {"administrator", "creator"}:
            await message.answer("The bot must be an administrator in that channel.")
            return
        await add_channel(db, str(chat.id), chat.title)
        await message.answer(f"✅ <b>{escape(chat.title or parts[1])}</b> added to destinations.", parse_mode="HTML")
    except Exception:
        await message.answer("Could not access this channel. Check its username and the bot's permissions.")


@router.message(Command("removechannel"))
async def remove_channel_handler(message: Message, db) -> None:
    if not await can_manage_channels(db, message.from_user.id, settings.owner_id_set):
        await message.answer("⛔ Channel manager access required.")
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Usage: /removechannel @channel")
        return
    try:
        chat = await message.bot.get_chat(parts[1])
        removed = await remove_channel(db, str(chat.id))
    except Exception:
        removed = await remove_channel(db, parts[1])
    await message.answer("✅ Channel removed from future publishing." if removed else "Channel is not active.")


@router.callback_query(F.data == "admin:team")
async def admin_team(callback: CallbackQuery, db) -> None:
    if callback.from_user.id not in settings.owner_id_set:
        role = await db.fetchval("SELECT role FROM roles WHERE user_id = $1", callback.from_user.id)
        if role != "admin":
            await callback.answer("Only owners and admins can view team roles.", show_alert=True)
            return
    rows = await list_team(db)
    await callback.answer()
    if rows:
        lines = [
            f"• <code>{row['user_id']}</code> · @{escape(row['username'] or 'no_username')} · <b>{escape(row['role'])}</b>"
            for row in rows
        ]
        listing = "\n".join(lines)
    else:
        listing = "No additional team members yet."
    await callback.message.answer(
        "🛡️ <b>TEAM & PERMISSIONS</b>\n\n"
        f"{listing}\n\n"
        "Set a role:\n"
        "<code>/setrole USER_ID moderator</code>\n"
        "<code>/setrole USER_ID admin</code>\n"
        "<code>/setrole USER_ID channel_manager</code>\n"
        "<code>/setrole USER_ID user</code>",
        parse_mode="HTML",
        reply_markup=admin_dashboard(),
    )


@router.message(Command("setrole"))
async def set_role_handler(message: Message, db) -> None:
    parts = (message.text or "").split()
    if len(parts) != 3 or not parts[1].isdigit() or parts[2] not in ALLOWED_ROLES:
        await message.answer("Usage: /setrole USER_ID admin|moderator|channel_manager|user")
        return
    is_owner = message.from_user.id in settings.owner_id_set
    actor_role = await db.fetchval("SELECT role FROM roles WHERE user_id = $1", message.from_user.id)
    if not is_owner and actor_role != "admin":
        await message.answer("⛔ Only owners or admins can assign roles.")
        return
    if parts[2] == "admin" and not is_owner:
        await message.answer("Only the primary owner can promote another admin.")
        return
    target_id = int(parts[1])
    await db.execute(
        "INSERT INTO users(user_id) VALUES($1) ON CONFLICT(user_id) DO NOTHING",
        target_id,
    )
    await set_role(db, target_id, parts[2])
    await message.answer(f"✅ Role for <code>{target_id}</code> updated to <b>{parts[2]}</b>.", parse_mode="HTML")


@router.callback_query(F.data == "admin:reports")
async def admin_reports(callback: CallbackQuery, db) -> None:
    if not await is_staff(db, callback.from_user.id, settings.owner_id_set):
        await callback.answer("Moderator access required.", show_alert=True)
        return
    rows = await get_open_reports(db, 15)
    await callback.answer()
    if not rows:
        await callback.message.answer("🌟 No open reports. Your queue is clear!", reply_markup=admin_dashboard())
        return
    await callback.message.answer(f"🚩 <b>{len(rows)} open report(s)</b>", parse_mode="HTML")
    for row in rows:
        await callback.message.answer(
            f"🚩 <b>REPORT #{row['id']}</b> · Listing #{row['ad_id']}\n"
            f"Reporter: <code>{row['reporter_id']}</code>\n"
            f"Reason: {escape(row['reason'])}\n\n"
            f"{escape(row['body'][:900])}",
            parse_mode="HTML",
            reply_markup=report_keyboard(row["id"]),
        )


@router.callback_query(F.data.startswith("report:close:") | F.data.startswith("report:dismiss:"))
async def close_report_callback(callback: CallbackQuery, db) -> None:
    if not await is_staff(db, callback.from_user.id, settings.owner_id_set):
        await callback.answer("Moderator access required.", show_alert=True)
        return
    try:
        action, raw_id = callback.data.rsplit(":", 1)
        report_id = int(raw_id)
    except ValueError:
        await callback.answer("Invalid report.", show_alert=True)
        return
    status = "dismissed" if action == "report:dismiss" else "reviewed"
    changed = await close_report(db, report_id, status)
    if changed:
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.answer("Report updated.")
    else:
        await callback.answer("This report is already closed.", show_alert=True)


@router.callback_query(F.data == "admin:recent")
async def admin_recent(callback: CallbackQuery, db) -> None:
    if not await can_open_panel(db, callback.from_user.id):
        await callback.answer("Access denied.", show_alert=True)
        return
    rows = await db.fetch(
        "SELECT id, body, status, created_at FROM ads ORDER BY created_at DESC LIMIT 10"
    )
    await callback.answer()
    if not rows:
        await callback.message.answer("No listings yet.")
        return
    lines = [
        f"• <b>#{row['id']}</b> · {escape(row['status'])} · {escape(row['body'][:90])}"
        for row in rows
    ]
    await callback.message.answer(
        "🧾 <b>RECENT LISTINGS</b>\n\n" + "\n".join(lines),
        parse_mode="HTML",
        reply_markup=admin_dashboard(),
    )


@router.callback_query(F.data.startswith("ad:"))
async def moderate_callback(callback: CallbackQuery, state: FSMContext, db) -> None:
    if not await is_staff(db, callback.from_user.id, settings.owner_id_set):
        await callback.answer("Moderator access required.", show_alert=True)
        return
    try:
        _, action, raw_id = callback.data.split(":")
        ad_id = int(raw_id)
    except (ValueError, AttributeError):
        await callback.answer("Invalid action.", show_alert=True)
        return

    status = {"approve": "approved", "reject": "rejected"}.get(action)
    if not status:
        await callback.answer("Invalid action.", show_alert=True)
        return
    ad = await get_ad(db, ad_id)
    if not ad or ad["status"] != "pending":
        await callback.answer("This listing has already been reviewed.", show_alert=True)
        return

    if status == "rejected":
        await state.clear()
        await state.update_data(rejection_ad_id=ad_id)
        await state.set_state(RejectionForm.reason)
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer(
            f"⛔ <b>REJECT LISTING #{ad_id}</b>\n\n"
            "Type a clear reason (5–1000 characters). This exact reason will be sent to the advertiser.",
            parse_mode="HTML",
            reply_markup=rejection_cancel_keyboard(),
        )
        await callback.answer("Waiting for rejection reason.")
        return

    channels = await get_channels(db) if status == "approved" else []
    if status == "approved" and not channels:
        await callback.answer("Add a destination channel first.", show_alert=True)
        return
    changed = await set_ad_status(db, ad_id, status, callback.from_user.id)
    if not changed:
        await callback.answer("This listing has already been reviewed.", show_alert=True)
        return

    published = 0
    failures = 0
    if status == "approved":
        items = decode_media_items(ad)
        text = (
            f"🌈 <b>ARYASHOP · FEATURED LISTING</b>\n\n"
            f"{escape(ad['body'])}\n\n"
            f"🆔 Listing: <code>#{ad_id}</code>"
        )
        if ad["public_contact"]:
            text += f"\n💬 Public contact: {escape(ad['public_contact'])}"
        for channel in channels:
            channel_id = channel["channel_id"]
            try:
                caption = text if items and len(text) <= 900 else None
                media_ids = await send_media_items(callback.bot, channel_id, items, caption)
                for message_id in media_ids:
                    await record_publication(db, ad_id, channel_id, message_id)
                if not caption or not media_ids:
                    post_text = text
                else:
                    post_text = "✨ <b>Tap below to contact the advertiser or report this listing.</b>"
                post = await callback.bot.send_message(
                    channel_id,
                    post_text,
                    parse_mode="HTML",
                    reply_markup=contact_keyboard("", ad_id),
                )
                await record_publication(db, ad_id, channel_id, post.message_id)
                published += 1
            except Exception:
                failures += 1

        if published == 0:
            await reopen_ad(db, ad_id)
            await callback.message.answer(
                f"⚠️ Listing #{ad_id} could not be published. It has been returned to the pending queue. Check bot channel permissions."
            )
        elif failures:
            await callback.message.answer(
                f"✅ Listing #{ad_id} published to {published} channel(s); {failures} channel(s) failed."
            )
        else:
            await callback.message.answer(
                f"🎉 Listing #{ad_id} approved and published to {published} channel(s)!"
            )
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("Done!")


@router.callback_query(F.data == "adreject:cancel")
async def cancel_rejection(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer("Rejection cancelled.")
    await callback.message.answer("No change was made to the listing. It is still pending review.")


@router.message(RejectionForm.reason, F.text)
async def submit_rejection_reason(message: Message, state: FSMContext, db) -> None:
    if not await is_staff(db, message.from_user.id, settings.owner_id_set):
        await state.clear()
        await message.answer("⛔ Moderator access required.")
        return
    reason = (message.text or "").strip()
    if reason.startswith("/cancel"):
        await state.clear()
        await message.answer("Rejection cancelled. The listing is still pending.")
        return
    if len(reason) < 5 or len(reason) > 1000:
        await message.answer("Please enter a reason between 5 and 1000 characters.")
        return

    data = await state.get_data()
    ad_id = data.get("rejection_ad_id")
    ad = await get_ad(db, ad_id) if ad_id else None
    if not ad or ad["status"] != "pending":
        await state.clear()
        await message.answer("This listing is no longer waiting for review.")
        return

    changed = await set_ad_status(
        db, ad_id, "rejected", message.from_user.id, rejection_reason=reason
    )
    await state.clear()
    if not changed:
        await message.answer("This listing was already reviewed by another moderator.")
        return

    language = await get_user_language(db, ad["user_id"])
    if language == "en":
        notice = (
            f"⛔ <b>Your Aryashop listing #{ad_id} was not approved.</b>\n\n"
            f"<b>Reason from the moderation team:</b>\n{escape(reason)}\n\n"
            "You can edit the listing and submit a new one if it follows the marketplace rules."
        )
    else:
        notice = (
            f"⛔ <b>آگهی شماره {ad_id} تأیید نشد.</b>\n\n"
            f"<b>دلیل تیم بررسی:</b>\n{escape(reason)}\n\n"
            "می‌تونی متن آگهی رو اصلاح کنی و دوباره طبق قوانین ثبتش کنی."
        )
    delivered = True
    try:
        await message.bot.send_message(ad["user_id"], notice, parse_mode="HTML")
    except Exception:
        delivered = False

    if delivered:
        await message.answer(f"✅ Listing #{ad_id} rejected. The reason was sent to the advertiser.")
    else:
        await message.answer(
            f"✅ Listing #{ad_id} rejected and the reason saved. The advertiser must start the bot to receive private notifications."
        )


@router.message(F.chat.type == "private", F.text, ~F.text.startswith("/"))
async def fallback_private(message: Message) -> None:
    if message.text and not message.text.startswith("/"):
        await message.answer("✨ Use /start to open the Aryashop main menu.")


# Owner-only user directory and activity ledger.
OWNER_ACTIVITY_CATEGORIES = {
    "all": "همه",
    "account": "شروع و حساب",
    "ads": "آگهی‌ها",
    "support": "پشتیبانی",
    "search": "جست‌وجو",
    "browse": "مشاهده",
    "language": "زبان",
    "contact": "ارتباط",
    "report": "گزارش",
    "admin": "مدیریت",
    "interaction": "سایر تعاملات",
    "menu": "منو",
    "other": "متفرقه",
}


def _owner_only(user_id: int) -> bool:
    return user_id in settings.owner_id_set


def _date_label(value) -> str:
    return value.strftime("%Y-%m-%d %H:%M") if value else "ثبت نشده"


def _users_keyboard(rows, offset: int, total: int):
    buttons = []
    for row in rows:
        username = f"@{row['username']}" if row["username"] else "بدون یوزرنیم"
        name = " ".join(x for x in (row["first_name"], row["last_name"]) if x) or username
        label = f"{name[:22]} · {row['user_id']}"
        buttons.append([InlineKeyboardButton(
            text=label[:60], callback_data=f"admin:user:{row['user_id']}:{offset}"
        )])
    nav = []
    if offset > 0:
        nav.append(InlineKeyboardButton(text="⬅️ قبلی", callback_data=f"admin:users:{max(0, offset-8)}"))
    nav.append(InlineKeyboardButton(text=f"{min(offset+len(rows), total)}/{total}", callback_data="admin:users:noop"))
    if offset + 8 < total:
        nav.append(InlineKeyboardButton(text="بعدی ➡️", callback_data=f"admin:users:{offset+8}"))
    if nav:
        buttons.append(nav)
    buttons.append([InlineKeyboardButton(text="📚 گزارش فعالیت‌ها", callback_data="admin:activity:all:0")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


async def render_users_page(target: Message, db, offset: int = 0, edit: bool = False):
    total = await count_users(db)
    if total == 0:
        text = "هنوز کاربری ثبت نشده."
        if edit:
            await target.edit_text(text)
        else:
            await target.answer(text)
        return
    offset = max(0, min(offset, max(total - 1, 0)))
    rows = await get_users_page(db, 8, offset)
    lines = [
        f"• <code>{row['user_id']}</code> · "
        f"{escape('@' + row['username'] if row['username'] else 'بدون یوزرنیم')} · "
        f"آگهی: {row['ad_count']} · تعامل: {row['interaction_count']}"
        for row in rows
    ]
    text = (
        f"👥 <b>مدیریت کاربران · {offset+1} تا {min(offset+len(rows), total)} از {total}</b>\n\n"
        + "\n".join(lines)
        + "\n\nبرای جزئیات کامل روی کاربر بزن."
    )
    markup = _users_keyboard(rows, offset, total)
    if edit:
        await target.edit_text(text, parse_mode="HTML", reply_markup=markup)
    else:
        await target.answer(text, parse_mode="HTML", reply_markup=markup)


@router.callback_query(F.data.startswith("admin:users:"))
async def admin_users_page(callback: CallbackQuery, db):
    if not _owner_only(callback.from_user.id):
        await callback.answer("فقط مالک اصلی به اطلاعات کاربران دسترسی دارد.", show_alert=True)
        return
    raw = callback.data.rsplit(":", 1)[1]
    if raw == "noop":
        await callback.answer()
        return
    try:
        offset = int(raw)
    except ValueError:
        await callback.answer("صفحه نامعتبر است.", show_alert=True)
        return
    await callback.answer()
    await render_users_page(callback.message, db, offset, edit=True)


@router.callback_query(F.data.startswith("admin:user:"))
async def admin_user_profile(callback: CallbackQuery, db):
    if not _owner_only(callback.from_user.id):
        await callback.answer("فقط مالک اصلی به اطلاعات کاربران دسترسی دارد.", show_alert=True)
        return
    parts = callback.data.split(":")
    try:
        user_id = int(parts[2])
        offset = int(parts[3]) if len(parts) > 3 else 0
    except (ValueError, IndexError):
        await callback.answer("شناسه کاربر نامعتبر است.", show_alert=True)
        return
    await callback.answer()
    await send_admin_user_profile(callback.message, db, user_id, offset)


@router.callback_query(F.data.startswith("admin:userback:"))
async def admin_user_back(callback: CallbackQuery, db):
    if not _owner_only(callback.from_user.id):
        await callback.answer("دسترسی غیرمجاز.", show_alert=True)
        return
    try:
        offset = int(callback.data.rsplit(":", 1)[1])
    except ValueError:
        offset = 0
    await callback.answer()
    await render_users_page(callback.message, db, offset, edit=True)


async def send_admin_user_profile(target: Message, db, user_id: int, back_offset: int = 0):
    profile = await get_user_admin_profile(db, user_id)
    if not profile:
        await target.answer("کاربر پیدا نشد.")
        return
    username = f"@{profile['username']}" if profile["username"] else "بدون یوزرنیم"
    display_name = " ".join(x for x in (profile["first_name"], profile["last_name"]) if x) or "ثبت نشده"
    ads = await get_user_ads_admin(db, user_id, 8)
    lines = [
        f"👤 <b>پروفایل کاربر</b>",
        f"🆔 شناسه: <code>{user_id}</code>",
        f"🔗 یوزرنیم: {escape(username)}",
        f"نام نمایشی: {escape(display_name)}",
        f"🌐 زبان بات: {escape(profile['language'])} · زبان تلگرام: {escape(profile['language_code'] or 'نامشخص')}",
        f"🗓 اولین مشاهده: {_date_label(profile['first_seen_at'] or profile['created_at'])}",
        f"🚀 اولین Start ثبت‌شده: {_date_label(profile['started_at'])}",
        f"🕓 آخرین فعالیت: {_date_label(profile['last_seen_at'])}",
        f"🔁 Start از زمان فعال‌سازی گزارش: {profile['start_count']} · تعاملات ثبت‌شده: {profile['interaction_count']}",
        f"📦 آگهی‌ها: {profile['ad_count']} کل | {profile['pending_ads']} در انتظار | {profile['approved_ads']} تأیید | {profile['rejected_ads']} رد | {profile['expired_ads']} منقضی",
        f"💬 تیکت‌ها: {profile['ticket_count']} · رخدادهای ثبت‌شده: {profile['event_count']}",
        "",
        "<b>آخرین آگهی‌ها:</b>",
    ]
    if ads:
        for ad in ads:
            preview = escape(ad["body"][:75].replace("\n", " "))
            contact = f" · راه ارتباطی: {escape(ad['public_contact'])}" if ad["public_contact"] else ""
            lines.append(
                f"• <b>#{ad['id']}</b> · {escape(ad['status'])} · {_date_label(ad['created_at'])}{contact}\n  {preview}"
            )
    else:
        lines.append("هنوز آگهی ثبت نکرده.")
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ بازگشت به کاربران", callback_data=f"admin:userback:{back_offset}")]
    ])
    await target.answer("\n".join(lines), parse_mode="HTML", reply_markup=keyboard)


@router.message(Command("user"))
async def admin_user_lookup(message: Message, db):
    if not _owner_only(message.from_user.id):
        await message.answer("⛔ فقط مالک اصلی به اطلاعات کاربران دسترسی دارد.")
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("روش استفاده: <code>/user 123456789</code> یا <code>/user @username</code>", parse_mode="HTML")
        return
    user = await find_user_for_admin(db, parts[1])
    if not user:
        await message.answer("کاربری با این شناسه یا یوزرنیم پیدا نشد.")
        return
    await send_admin_user_profile(message, db, user["user_id"])


def _activity_keyboard(category: str, offset: int, total: int, count: int):
    rows = [
        [
            InlineKeyboardButton(text="همه", callback_data="admin:activity:all:0"),
            InlineKeyboardButton(text="حساب", callback_data="admin:activity:account:0"),
            InlineKeyboardButton(text="آگهی", callback_data="admin:activity:ads:0"),
        ],
        [
            InlineKeyboardButton(text="پشتیبانی", callback_data="admin:activity:support:0"),
            InlineKeyboardButton(text="جست‌وجو", callback_data="admin:activity:search:0"),
            InlineKeyboardButton(text="بازدید", callback_data="admin:activity:browse:0"),
        ],
        [
            InlineKeyboardButton(text="تماس", callback_data="admin:activity:contact:0"),
            InlineKeyboardButton(text="گزارش", callback_data="admin:activity:report:0"),
            InlineKeyboardButton(text="زبان", callback_data="admin:activity:language:0"),
        ],
        [
            InlineKeyboardButton(text="مدیریت", callback_data="admin:activity:admin:0"),
            InlineKeyboardButton(text="سایر", callback_data="admin:activity:interaction:0"),
        ],
    ]
    nav = []
    if offset > 0:
        nav.append(InlineKeyboardButton(text="⬅️ قبلی", callback_data=f"admin:activity:{category}:{max(0, offset-10)}"))
    nav.append(InlineKeyboardButton(text=f"{min(offset+count, total)}/{total}", callback_data="admin:activity:noop"))
    if offset + 10 < total:
        nav.append(InlineKeyboardButton(text="بعدی ➡️", callback_data=f"admin:activity:{category}:{offset+10}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton(text="👥 فهرست کاربران", callback_data="admin:users:0")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def render_activity_page(target: Message, db, category: str = "all", offset: int = 0, edit: bool = False):
    if category not in OWNER_ACTIVITY_CATEGORIES:
        category = "all"
    total = await count_activity(db, category)
    if total == 0:
        text = f"📚 <b>گزارش فعالیت · {OWNER_ACTIVITY_CATEGORIES[category]}</b>\n\nهنوز فعالیتی ثبت نشده."
        markup = _activity_keyboard(category, 0, 0, 0)
        if edit:
            await target.edit_text(text, parse_mode="HTML", reply_markup=markup)
        else:
            await target.answer(text, parse_mode="HTML", reply_markup=markup)
        return
    offset = max(0, min(offset, max(total - 1, 0)))
    rows = await get_activity_page(db, category, 10, offset)
    lines = []
    for row in rows:
        details = row["details"] or {}
        if isinstance(details, str):
            try:
                import json
                details = json.loads(details)
            except ValueError:
                details = {}
        person = f"@{row['username']}" if row["username"] else (row["first_name"] or "کاربر")
        action = escape(row["action"])
        extra = ""
        if details.get("object_id"):
            extra = f" · #{details['object_id']}"
        elif details.get("command"):
            extra = f" · <code>{escape(details['command'])}</code>"
        lines.append(
            f"• {_date_label(row['created_at'])}\n"
            f"  <b>{escape(OWNER_ACTIVITY_CATEGORIES.get(row['category'], row['category']))}</b> · {action}{extra}\n"
            f"  {escape(person)} · <code>{row['user_id'] or '—'}</code>"
        )
    text = f"📚 <b>گزارش فعالیت · {OWNER_ACTIVITY_CATEGORIES[category]}</b>\n\n" + "\n\n".join(lines)
    markup = _activity_keyboard(category, offset, total, len(rows))
    if edit:
        await target.edit_text(text, parse_mode="HTML", reply_markup=markup)
    else:
        await target.answer(text, parse_mode="HTML", reply_markup=markup)


@router.callback_query(F.data.startswith("admin:activity:"))
async def admin_activity_page(callback: CallbackQuery, db):
    if not _owner_only(callback.from_user.id):
        await callback.answer("فقط مالک اصلی به گزارش فعالیت‌ها دسترسی دارد.", show_alert=True)
        return
    parts = callback.data.split(":")
    if len(parts) > 2 and parts[2] == "noop":
        await callback.answer()
        return
    category = parts[2] if len(parts) > 2 else "all"
    try:
        offset = int(parts[3]) if len(parts) > 3 else 0
    except ValueError:
        await callback.answer("صفحه نامعتبر است.", show_alert=True)
        return
    await callback.answer()
    await render_activity_page(callback.message, db, category, offset, edit=True)


@router.callback_query(F.data == "admin:activity:noop")
async def admin_activity_noop(callback: CallbackQuery):
    await callback.answer()


@router.message(Command("activity"))
async def admin_activity_command(message: Message, db):
    if not _owner_only(message.from_user.id):
        await message.answer("⛔ فقط مالک اصلی به گزارش فعالیت‌ها دسترسی دارد.")
        return
    await render_activity_page(message, db)
