from datetime import datetime, timezone
from html import escape

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from app.config import settings
from app.database import (
    bump_ad,
    can_manage_channels,
    count_category_ads,
    get_ad,
    get_advanced_analytics,
    get_category_ads,
    get_favorite_ads,
    get_seller_profile,
    is_favorite,
    is_staff,
    set_ad_featured,
    set_user_blocked,
    toggle_favorite,
)
from app.i18n import t
from app.keyboards import CATEGORY_LABELS, category_filter_keyboard
from app.media import send_media_items
from app.database import decode_media_items

router = Router()

VALID_CATEGORIES = {"all", "electronics", "vehicles", "property", "services", "gaming", "other"}


def _category_label(language: str, category: str) -> str:
    if category == "all":
        return "همه دسته‌ها" if language == "fa" else "All categories"
    return CATEGORY_LABELS.get(language, CATEGORY_LABELS["en"]).get(category, category)


def _listing_keyboard(ad, user_id: int, category: str, page: int, language: str, favorite: bool):
    ad_id = ad["id"]
    rows = []
    media_items = decode_media_items(ad)
    if media_items:
        rows.append([InlineKeyboardButton(
            text="📎 مشاهده فایل‌ها" if language == "fa" else "📎 View media",
            callback_data=f"browse:media:{ad_id}",
        )])
    if ad["user_id"] != user_id:
        rows.append([
            InlineKeyboardButton(
                text="💬 ارتباط" if language == "fa" else "💬 Contact",
                callback_data=f"contact:ad:{ad_id}",
            ),
            InlineKeyboardButton(
                text="🚩 گزارش" if language == "fa" else "🚩 Report",
                callback_data=f"report:ad:{ad_id}",
            ),
        ])
    rows.append([
        InlineKeyboardButton(
            text=("⭐ حذف از ذخیره‌ها" if favorite else "⭐ ذخیره آگهی")
            if language == "fa" else
            ("⭐ Remove favorite" if favorite else "⭐ Save listing"),
            callback_data=f"favorite:toggle:{ad_id}:{category}:{page}",
        ),
        InlineKeyboardButton(
            text="👤 فروشنده" if language == "fa" else "👤 Seller",
            callback_data=f"seller:profile:{ad['user_id']}:{ad_id}:{category}:{page}",
        ),
    ])
    if ad["user_id"] == user_id:
        rows.append([InlineKeyboardButton(
            text="🔝 بالا آوردن آگهی" if language == "fa" else "🔝 Bump listing",
            callback_data=f"ad:bump:{ad_id}:{category}:{page}",
        )])
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(
            text="⬅️", callback_data=f"category:filter:{category}:{page-1}"
        ))
    nav.append(InlineKeyboardButton(
        text=f"{page+1}", callback_data="category:noop"
    ))
    total = None
    # The page counter is intentionally informational; the next button is added by renderer.
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton(
        text="🗂 تغییر دسته‌بندی" if language == "fa" else "🗂 Change category",
        callback_data="menu:categories",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def show_categories(target: Message, language: str = "fa") -> None:
    await target.answer(
        "🗂 <b>دسته‌بندی آگهی‌ها</b>\nدسته موردنظرت رو انتخاب کن:"
        if language == "fa" else
        "🗂 <b>Listing categories</b>\nChoose a category to browse:",
        parse_mode="HTML",
        reply_markup=category_filter_keyboard(language),
    )


async def render_category_page(
    target: Message,
    db,
    user_id: int,
    category: str = "all",
    page: int = 0,
    language: str | None = None,
    edit: bool = False,
) -> None:
    language = language or "fa"
    if category not in VALID_CATEGORIES:
        category = "all"
    total = await count_category_ads(db, category)
    if total <= 0:
        text = (
            f"🗂 <b>{escape(_category_label(language, category))}</b>\nهنوز آگهی تأییدشده‌ای در این دسته نیست."
            if language == "fa" else
            f"🗂 <b>{escape(_category_label(language, category))}</b>\nNo approved listings in this category yet."
        )
        markup = category_filter_keyboard(language)
        if edit:
            await target.edit_text(text, parse_mode="HTML", reply_markup=markup)
        else:
            await target.answer(text, parse_mode="HTML", reply_markup=markup)
        return
    page = max(0, min(page, total - 1))
    rows = await get_category_ads(db, category, 1, page)
    if not rows:
        return
    ad = rows[0]
    items = decode_media_items(ad)
    favorite = await is_favorite(db, user_id, ad["id"])
    label = _category_label(language, ad["category"] or "other")
    active_feature = bool(ad["featured_until"] and ad["featured_until"] > datetime.now(timezone.utc))
    text = (
        f"🌈 <b>ARYASHOP · #{ad['id']}</b>\n"
        f"🗂 {escape(label)}"
        + (" · ⭐ <b>ویژه</b>" if active_feature and language == "fa" else (" · ⭐ <b>Featured</b>" if active_feature else ""))
        + f"\n<i>{page+1} / {total}</i>\n\n"
        + f"{escape(ad['body'][:3000])}\n\n"
        + (f"📎 {len(items)} فایل پیوست" if language == "fa" else f"📎 {len(items)} attachment(s)")
    )
    markup = _listing_keyboard(ad, user_id, category, page, language, favorite)
    rows_markup = markup.inline_keyboard
    nav_row = rows_markup[-2] if len(rows_markup) >= 2 else []
    # Rebuild the navigation row with a real next-page guard.
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"category:filter:{category}:{page-1}"))
    nav.append(InlineKeyboardButton(text=f"{page+1}/{total}", callback_data="category:noop"))
    if page + 1 < total:
        nav.append(InlineKeyboardButton(text="➡️", callback_data=f"category:filter:{category}:{page+1}"))
    if len(rows_markup) >= 2:
        rows_markup[-2] = nav
    if edit:
        await target.edit_text(text, parse_mode="HTML", reply_markup=markup)
    else:
        await target.answer(text, parse_mode="HTML", reply_markup=markup)


async def show_favorites(target: Message, db, user_id: int) -> None:
    language = await _user_language(db, user_id)
    rows = await get_favorite_ads(db, user_id, 20)
    if not rows:
        await target.answer(
            "⭐ هنوز آگهی‌ای ذخیره نکردی." if language == "fa" else "⭐ You have no saved listings yet.",
            reply_markup=category_filter_keyboard(language),
        )
        return
    await target.answer(
        f"⭐ <b>آگهی‌های ذخیره‌شده · {len(rows)}</b>"
        if language == "fa" else
        f"⭐ <b>Saved listings · {len(rows)}</b>",
        parse_mode="HTML",
    )
    for ad in rows:
        favorite = True
        markup = _listing_keyboard(ad, user_id, "all", 0, language, favorite)
        items = decode_media_items(ad)
        label = _category_label(language, ad["category"] or "other")
        await target.answer(
            f"📦 <b>#{ad['id']}</b> · {escape(label)}\n\n{escape(ad['body'][:1800])}\n\n"
            + (f"📎 {len(items)} فایل" if language == "fa" else f"📎 {len(items)} attachment(s)"),
            parse_mode="HTML",
            reply_markup=markup,
        )


async def _user_language(db, user_id: int) -> str:
    from app.database import get_user_language
    return await get_user_language(db, user_id)


@router.callback_query(F.data == "menu:categories")
async def categories_menu(callback: CallbackQuery, db) -> None:
    language = await _user_language(db, callback.from_user.id)
    await callback.answer()
    await show_categories(callback.message, language)


@router.callback_query(F.data == "menu:favorites")
async def favorites_menu(callback: CallbackQuery, db) -> None:
    await callback.answer()
    await show_favorites(callback.message, db, callback.from_user.id)


@router.message(Command("favorites"))
async def favorites_command(message: Message, db) -> None:
    await show_favorites(message, db, message.from_user.id)


@router.callback_query(F.data.startswith("category:filter:"))
async def category_filter(callback: CallbackQuery, db) -> None:
    parts = callback.data.split(":")
    if len(parts) != 4:
        await callback.answer("Invalid category filter.", show_alert=True)
        return
    category = parts[2]
    try:
        page = int(parts[3])
    except ValueError:
        await callback.answer("Invalid page.", show_alert=True)
        return
    if category not in VALID_CATEGORIES:
        await callback.answer("Invalid category.", show_alert=True)
        return
    language = await _user_language(db, callback.from_user.id)
    await callback.answer()
    await render_category_page(
        callback.message, db, callback.from_user.id, category, page, language, edit=True
    )


@router.callback_query(F.data == "category:noop")
async def category_noop(callback: CallbackQuery) -> None:
    await callback.answer()


@router.callback_query(F.data.startswith("favorite:toggle:"))
async def favorite_toggle(callback: CallbackQuery, db) -> None:
    parts = callback.data.split(":")
    if len(parts) != 5:
        await callback.answer("Invalid favorite action.", show_alert=True)
        return
    try:
        ad_id, page = int(parts[2]), int(parts[4])
    except ValueError:
        await callback.answer("Invalid listing.", show_alert=True)
        return
    category = parts[3]
    ad = await get_ad(db, ad_id)
    if not ad or ad["status"] != "approved":
        await callback.answer("This listing is unavailable.", show_alert=True)
        return
    added = await toggle_favorite(db, callback.from_user.id, ad_id)
    language = await _user_language(db, callback.from_user.id)
    await callback.answer(
        "به ذخیره‌ها اضافه شد ⭐" if added and language == "fa" else
        "از ذخیره‌ها حذف شد." if language == "fa" else
        "Saved to favorites ⭐" if added else "Removed from favorites."
    )
    await render_category_page(
        callback.message, db, callback.from_user.id, category, page, language, edit=True
    )


@router.callback_query(F.data.startswith("seller:profile:"))
async def seller_profile(callback: CallbackQuery, db) -> None:
    parts = callback.data.split(":")
    if len(parts) != 6:
        await callback.answer("Invalid seller profile.", show_alert=True)
        return
    try:
        seller_id, ad_id, page = int(parts[2]), int(parts[3]), int(parts[5])
    except ValueError:
        await callback.answer("Invalid seller profile.", show_alert=True)
        return
    category = parts[4] if parts[4] in VALID_CATEGORIES else "all"
    profile = await get_seller_profile(db, seller_id)
    if not profile:
        await callback.answer("Seller profile unavailable.", show_alert=True)
        return
    language = await _user_language(db, callback.from_user.id)
    name = " ".join(x for x in (profile["first_name"],) if x) or (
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
            callback_data=f"seller:back:{ad_id}:{category}:{page}",
        )
    ]])
    await callback.answer()
    await callback.message.answer(text, parse_mode="HTML", reply_markup=markup)


@router.callback_query(F.data.startswith("seller:back:"))
async def seller_back(callback: CallbackQuery, db) -> None:
    parts = callback.data.split(":")
    try:
        ad_id, page = int(parts[2]), int(parts[4])
        category = parts[3]
    except (ValueError, IndexError):
        await callback.answer("Invalid listing.", show_alert=True)
        return
    ad = await get_ad(db, ad_id)
    if not ad or ad["status"] != "approved":
        await callback.answer("This listing is no longer available.", show_alert=True)
        return
    language = await _user_language(db, callback.from_user.id)
    await callback.answer()
    await render_category_page(
        callback.message, db, callback.from_user.id, category, page, language, edit=True
    )


@router.callback_query(F.data.startswith("ad:bump:"))
async def bump_listing(callback: CallbackQuery, db) -> None:
    parts = callback.data.split(":")
    try:
        ad_id, page = int(parts[2]), int(parts[4])
        category = parts[3]
    except (ValueError, IndexError):
        await callback.answer("Invalid listing.", show_alert=True)
        return
    bumped = await bump_ad(db, callback.from_user.id, ad_id)
    language = await _user_language(db, callback.from_user.id)
    await callback.answer(
        "✅ آگهی به ابتدای فهرست منتقل شد؛ هر ۲۴ ساعت یک‌بار." if bumped and language == "fa" else
        "⏳ این آگهی در ۲۴ ساعت گذشته بالا آورده شده." if language == "fa" else
        "✅ Listing moved up. You can bump it once every 24 hours." if bumped else
        "⏳ This listing has already been bumped in the last 24 hours.",
        show_alert=not bumped,
    )
    if bumped:
        await render_category_page(
            callback.message, db, callback.from_user.id, category, page, language, edit=True
        )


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
        f"⭐ ذخیره‌شده‌ها: <b>{stats['saved_ads_total']}</b>\n"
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
