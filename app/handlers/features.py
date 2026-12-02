from html import escape

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from app.config import settings
from app.database import (
    bump_ad,
    can_manage_channels,
    get_ad,
    get_advanced_analytics,
    get_seller_profile,
    get_user_language,
    is_staff,
    set_ad_featured,
    set_user_blocked,
)

router = Router()


@router.callback_query(F.data.startswith("seller:profile:"))
async def seller_profile(callback: CallbackQuery, db) -> None:
    parts = callback.data.split(":")
    if len(parts) != 5:
        await callback.answer("Invalid seller profile.", show_alert=True)
        return
    try:
        seller_id, ad_id, page = int(parts[2]), int(parts[3]), int(parts[4])
    except ValueError:
        await callback.answer("Invalid seller profile.", show_alert=True)
        return

    profile = await get_seller_profile(db, seller_id)
    if not profile:
        await callback.answer("Seller profile unavailable.", show_alert=True)
        return
    language = await get_user_language(db, callback.from_user.id)
    name = profile["first_name"] or (
        f"@{profile['username']}" if profile["username"] else
        ("کاربر آریاشاپ" if language == "fa" else "Aryashop member")
    )
    username = f"@{profile['username']}" if profile["username"] else (
        "ندارد" if language == "fa" else "Not set"
    )
    joined = profile["created_at"].strftime("%Y-%m-%d") if profile["created_at"] else "—"
    text = (
        f"👤 <b>پروفایل فروشنده</b>\nنام: {escape(name)}\nیوزرنیم: {escape(username)}\n"
        f"📦 کل آگهی‌ها: {profile['total_ads']}\n✅ آگهی‌های تأییدشده: {profile['approved_ads']}\nعضویت: {joined}"
        if language == "fa" else
        f"👤 <b>Seller profile</b>\nName: {escape(name)}\nUsername: {escape(username)}\n"
        f"📦 Total listings: {profile['total_ads']}\n✅ Approved: {profile['approved_ads']}\nMember since: {joined}"
    )
    markup = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(
            text="⬅️ بازگشت به آگهی" if language == "fa" else "⬅️ Back to listing",
            callback_data=f"seller:back:{ad_id}:{page}",
        )
    ]])
    await callback.answer()
    await callback.message.answer(text, parse_mode="HTML", reply_markup=markup)


@router.callback_query(F.data.startswith("seller:back:"))
async def seller_back(callback: CallbackQuery, db) -> None:
    parts = callback.data.split(":")
    try:
        ad_id, page = int(parts[2]), int(parts[3])
    except (ValueError, IndexError):
        await callback.answer("Invalid listing.", show_alert=True)
        return
    ad = await get_ad(db, ad_id)
    if not ad or ad["status"] != "approved":
        await callback.answer("This listing is no longer available.", show_alert=True)
        return
    from app.handlers.ads import render_browse_page
    language = await get_user_language(db, callback.from_user.id)
    await callback.answer()
    await render_browse_page(callback.message, db, language, page, edit=True)


@router.callback_query(F.data.startswith("ad:bump:"))
async def bump_listing(callback: CallbackQuery, db) -> None:
    parts = callback.data.split(":")
    try:
        ad_id, page = int(parts[2]), int(parts[3])
    except (ValueError, IndexError):
        await callback.answer("Invalid listing.", show_alert=True)
        return
    bumped = await bump_ad(db, callback.from_user.id, ad_id)
    language = await get_user_language(db, callback.from_user.id)
    if language == "fa":
        message = "✅ آگهی به ابتدای فهرست منتقل شد؛ هر ۲۴ ساعت یک‌بار." if bumped else "⏳ این آگهی در ۲۴ ساعت گذشته بالا آورده شده."
    else:
        message = "✅ Listing moved up. You can bump it once every 24 hours." if bumped else "⏳ This listing has already been bumped in the last 24 hours."
    await callback.answer(message, show_alert=not bumped)
    if bumped:
        from app.handlers.ads import render_browse_page
        await render_browse_page(callback.message, db, language, page, edit=True)


@router.callback_query(F.data.startswith("admin:feature:"))
async def feature_listing_callback(callback: CallbackQuery, db) -> None:
    if not await is_staff(db, callback.from_user.id, settings.owner_id_set):
        await callback.answer("Staff access required.", show_alert=True)
        return
    try:
        ad_id = int(callback.data.rsplit(":", 1)[1])
    except ValueError:
        await callback.answer("Invalid listing.", show_alert=True)
        return
    featured = await set_ad_featured(db, ad_id, 24)
    await callback.answer(
        "آگهی برای ۲۴ ساعت ویژه شد ⭐" if featured else "آگهی تأییدشده پیدا نشد.",
        show_alert=True,
    )


@router.message(Command("feature"))
async def feature_listing_command(message: Message, db) -> None:
    if not await is_staff(db, message.from_user.id, settings.owner_id_set):
        await message.answer("⛔ فقط اعضای تیم مدیریت می‌تونن آگهی رو ویژه کنن.")
        return
    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("روش استفاده: /feature AD_ID")
        return
    featured = await set_ad_featured(db, int(parts[1]), 24)
    await message.answer("⭐ آگهی برای ۲۴ ساعت ویژه شد." if featured else "آگهی تأییدشده پیدا نشد.")


@router.callback_query(F.data == "admin:analytics")
async def admin_analytics(callback: CallbackQuery, db) -> None:
    if not (
        await is_staff(db, callback.from_user.id, settings.owner_id_set)
        or await can_manage_channels(db, callback.from_user.id, settings.owner_id_set)
    ):
        await callback.answer("Staff access required.", show_alert=True)
        return
    stats = await get_advanced_analytics(db)
    text = (
        "📈 <b>آمار پیشرفته · ۷ روز اخیر</b>\n\n"
        f"👥 کاربران جدید: <b>{stats['new_users_7d']}</b>\n"
        f"🟢 کاربران فعال: <b>{stats['active_users_7d']}</b>\n"
        f"⚡ تعامل‌ها: <b>{stats['events_7d']}</b>\n"
        f"📦 آگهی‌های جدید: <b>{stats['new_ads_7d']}</b>\n"
        f"✅ تأییدشده: <b>{stats['approved_ads_7d']}</b>\n"
        f"⛔ ردشده: <b>{stats['rejected_ads_7d']}</b>\n"
        f"🌟 آگهی‌های ویژه فعال: <b>{stats['featured_ads']}</b>\n"
        f"🚩 گزارش‌های باز: <b>{stats['open_reports']}</b>"
    )
    await callback.answer()
    await callback.message.answer(text, parse_mode="HTML")


@router.message(Command("ban"))
async def owner_ban_user(message: Message, db) -> None:
    if message.from_user.id not in settings.owner_id_set:
        await message.answer("⛔ فقط مالک اصلی می‌تونه حساب کاربر رو مسدود کنه.")
        return
    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("روش استفاده: /ban USER_ID")
        return
    user_id = int(parts[1])
    if user_id in settings.owner_id_set or not await db.fetchval(
        "SELECT EXISTS(SELECT 1 FROM users WHERE user_id = $1)", user_id
    ):
        await message.answer("شناسه نامعتبره یا این حساب قابل مسدودکردن نیست.")
        return
    await set_user_blocked(db, user_id, True)
    await message.answer(f"⛔ حساب <code>{user_id}</code> مسدود شد.", parse_mode="HTML")


@router.message(Command("unban"))
async def owner_unban_user(message: Message, db) -> None:
    if message.from_user.id not in settings.owner_id_set:
        await message.answer("⛔ فقط مالک اصلی می‌تونه محدودیت حساب رو برداره.")
        return
    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("روش استفاده: /unban USER_ID")
        return
    user_id = int(parts[1])
    if not await db.fetchval("SELECT EXISTS(SELECT 1 FROM users WHERE user_id = $1)", user_id):
        await message.answer("کاربر پیدا نشد.")
        return
    await set_user_blocked(db, user_id, False)
    await message.answer(f"✅ محدودیت حساب <code>{user_id}</code> برداشته شد.", parse_mode="HTML")
