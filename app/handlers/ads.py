from html import escape
import asyncio
import logging
import re

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from app.config import settings
from app.database import (
    create_ad,
    create_contact_thread,
    create_report,
    decode_media_items,
    get_ad,
    get_contact_thread,
    get_latest_approved_ads,
    count_approved_ads,
    get_staff_ids,
    get_user_ads,
    get_user_language,
    ensure_user,
    get_user_admin_profile,
    log_user_event,
    search_approved_ads,
)
from app.i18n import t
from app.keyboards import main_menu, media_step_keyboard, moderation_keyboard, contact_keyboard, category_keyboard
from app.moderation import listing_rejection_reason
from app.media import send_media_items

router = Router()

BLOCKED_TERMS = (
    "password", "login code", "recovery code", "session string",
    "رمز عبور", "کد ورود", "کد تایید", "کد تأیید", "سشن"
)
MAX_MEDIA_ITEMS = 10
log = logging.getLogger(__name__)
TELEGRAM_USERNAME_RE = re.compile(r"@[A-Za-z][A-Za-z0-9_]{4,31}\Z")


def normalize_public_contact(value: str) -> str | None:
    """Accept Telegram usernames (including underscores) and t.me profile links."""
    contact = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", value).strip()
    if not contact:
        return None

    contact = re.sub(r"^https?://t\.me/", "", contact, flags=re.IGNORECASE)
    contact = re.sub(r"^t\.me/", "", contact, flags=re.IGNORECASE)
    contact = contact.split("?", 1)[0].strip("/")
    if not contact.startswith("@"):
        contact = "@" + contact

    return contact if TELEGRAM_USERNAME_RE.fullmatch(contact) else None


class AdForm(StatesGroup):
    body = State()
    category = State()
    media = State()
    contact = State()


class SearchForm(StatesGroup):
    query = State()


async def begin_ad(message: Message, state: FSMContext, db) -> None:
    await ensure_user(db, message.from_user.id, message.from_user.username)
    await state.clear()
    await state.set_state(AdForm.body)
    language = await get_user_language(db, message.from_user.id)
    prompt = (
        "🪄 <b>NEW LISTING · 1/3</b>\n\n"
        "✍️ Send your listing text (10–3000 characters).\n"
        "Add a title, price, location and useful details.\n\n"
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
        reply_markup=main_menu(False, language),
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
    if any(term in lowered for term in BLOCKED_TERMS) or listing_rejection_reason(body):
        await state.clear()
        await message.answer(
            "This listing was stopped because it may contain credentials or abusive language."
            if language == "en" else
            "این آگهی به‌دلیل وجود اطلاعات ورود یا عبارت توهین‌آمیز متوقف شد."
        )
        return

    await state.update_data(body=body, media_items=[])
    await state.set_state(AdForm.category)
    prompt_text = (
        "🗂 <b>NEW LISTING · 2/3</b>\\n\\nChoose the category for your listing."
        if language == "en" else
        "🗂 <b>ثبت آگهی · مرحله ۲ از ۳</b>\\n\\nدسته‌بندی مناسب آگهی رو انتخاب کن."
    )
    await message.answer(
        prompt_text, parse_mode="HTML", reply_markup=category_keyboard(language)
    )


@router.callback_query(F.data.startswith("adcat:"))
async def choose_ad_category(callback: CallbackQuery, state: FSMContext, db) -> None:
    if await state.get_state() != AdForm.category.state:
        await callback.answer("No active category step.", show_alert=True)
        return
    category = callback.data.split(":", 1)[1]
    allowed = {"electronics", "vehicles", "property", "services", "gaming", "other"}
    if category not in allowed:
        await callback.answer("Invalid category.", show_alert=True)
        return
    await state.update_data(category=category)
    await state.set_state(AdForm.media)
    language = await get_user_language(db, callback.from_user.id)
    prompt_text = (
        "📸 <b>NEW LISTING · 3/3</b>\\n\\nSend up to 10 photos, videos, documents, animations or audio files.\\nWhen finished, tap <b>Finish media</b>."
        if language == "en" else
        "📸 <b>ثبت آگهی · مرحله ۳ از ۳</b>\\n\\nتا ۱۰ عکس، ویدئو، فایل، گیف یا فایل صوتی بفرست.\\nوقتی تموم شد، روی <b>پایان فایل‌ها</b> بزن."
    )
    prompt = await callback.message.answer(
        prompt_text, parse_mode="HTML", reply_markup=media_step_keyboard(False, language)
    )
    await state.update_data(media_prompt_message_id=prompt.message_id)
    await callback.answer()



@router.message(AdForm.media, F.text)
async def media_text_hint(message: Message) -> None:
    await message.answer("📎 Send a photo, video, document, animation or audio file, then tap Finish media. Use /cancel to stop.")

@router.message(AdForm.media, F.photo | F.video | F.document | F.animation | F.audio | F.voice)
async def ad_media(message: Message, state: FSMContext, db) -> None:
    data = await state.get_data()
    items = list(data.get("media_items", []))
    if len(items) >= MAX_MEDIA_ITEMS:
        language = await get_user_language(db, message.from_user.id)
        await message.answer(
            "Media limit reached (10 files). Tap Finish media."
            if language == "en" else
            "به سقف ۱۰ فایل رسیدی؛ برای ادامه روی «پایان فایل‌ها» بزن."
        )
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
                reply_markup=media_step_keyboard(True, language),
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
    if not data.get("body") or not data.get("category"):
        await callback.answer("Listing details are incomplete.", show_alert=True)
        return
    # Never accept a free-form username: use only the username Telegram reports
    # for the account that owns this listing. Without one, in-bot contact remains available.
    contact = f"@{callback.from_user.username}" if callback.from_user.username else None
    await save_ad(callback, state, db, contact)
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
    raw_contact = message.text.strip()
    if raw_contact.casefold() in {"/skip", "skip", "رد کردن"}:
        await save_ad(message, state, db, None)
        return

    contact = normalize_public_contact(raw_contact)
    if not contact:
        await message.answer(
            "آیدی معتبر بفرست؛ مثلاً @Dixon_thekiller4. زیرخط (_) مجازه. "
            "یا دکمه «بدون راه ارتباطی» رو بزن."
        )
        return
    await save_ad(message, state, db, contact)


async def save_ad(event, state: FSMContext, db, contact: str | None) -> None:
    data = await state.get_data()
    user = event.from_user
    target_message = event.message if isinstance(event, CallbackQuery) else event

    try:
        if not data.get("body"):
            raise ValueError("The listing form has no saved body")
        await ensure_user(db, user.id, user.username)
        language = await get_user_language(db, user.id)
        ad_id = await create_ad(
            db, user.id, data["body"], data.get("media_items", []), contact,
            data.get("category", "other"),
        )
    except (ValueError, PermissionError) as exc:
        reason = str(exc)
        if reason == "listing_rate_limit":
            error_text = "⏳ برای جلوگیری از اسپم، حداکثر ۳ آگهی در هر ساعت مجازه. کمی بعد دوباره تلاش کن."
        elif reason == "duplicate_listing":
            error_text = "⚠️ آگهی مشابهی از طرف حسابت در ۲۴ ساعت گذشته ثبت شده."
        elif reason == "account_blocked":
            error_text = "⛔ دسترسی این حساب به ثبت آگهی محدود شده."
        else:
            error_text = "📱 ابتدا شماره خودت رو از طریق دکمه تلگرام تأیید کن."
        await target_message.answer(error_text)
        return
    except Exception:
        log.exception("Could not save listing for Telegram user %s", user.id)
        await target_message.answer(
            "❌ ثبت آگهی انجام نشد. اطلاعات فرم پاک نشده؛ دوباره تلاش کن. "
            "اگر مشکل تکرار شد، مدیر باید گزارش خطای ربات رو بررسی کنه."
        )
        return

    items = data.get("media_items", [])
    await state.clear()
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
        reply_markup=main_menu(False, language),
    )

    try:
        await log_user_event(
            db, user.id, "ads", "listing_created",
            {"ad_id": ad_id, "attachments": len(items)},
        )
    except Exception:
        log.exception("Could not record listing event %s", ad_id)

    # Keep the review queue compact: media is fetched only when a moderator asks for it.
    staff_ids = await get_staff_ids(db, settings.owner_id_set)
    async def notify_staff(staff_id: int) -> None:
        try:
            await event.bot.send_message(
                staff_id,
                f"🆕 <b>NEW LISTING · #{ad_id}</b>\n\n"
                f"{escape(data['body'][:2500])}\n\n"
                f"📎 Attachments: <b>{len(items)}</b>\n"
                "Media preview is available from the review buttons.",
                parse_mode="HTML",
                reply_markup=moderation_keyboard(ad_id),
            )
        except Exception:
            log.debug("Could not notify staff %s about listing %s", staff_id, ad_id)
    if staff_ids:
        async def notify_all_staff() -> None:
            await asyncio.gather(*(notify_staff(staff_id) for staff_id in staff_ids))
        asyncio.create_task(notify_all_staff())
    if settings.owner_id_set:
        asyncio.create_task(notify_owners_new_listing(event.bot, db, user.id, ad_id, len(items)))


async def notify_owners_new_listing(bot, db, user_id: int, ad_id: int, attachment_count: int) -> None:
    try:
        profile = await get_user_admin_profile(db, user_id)
        if not profile:
            return
        display_name = " ".join(
            value for value in (profile["first_name"], profile["last_name"]) if value
        ) or "نام ثبت نشده"
        username = f"@{profile['username']}" if profile["username"] else "بدون یوزرنیم"
        started = profile["started_at"].strftime("%Y-%m-%d %H:%M") if profile["started_at"] else "ثبت نشده"
        first_seen = profile["first_seen_at"].strftime("%Y-%m-%d %H:%M") if profile["first_seen_at"] else "ثبت نشده"
        last_seen = profile["last_seen_at"].strftime("%Y-%m-%d %H:%M") if profile["last_seen_at"] else "ثبت نشده"
        notice = (
            f"📥 <b>آگهی جدید ثبت شد · #{ad_id}</b>\n"
            f"👤 نام: {escape(display_name)}\n"
            f"🔗 یوزرنیم: {escape(username)}\n"
            f"🆔 شناسه کاربر: <code>{user_id}</code>\n"
            f"🌐 زبان تلگرام: {escape(profile['language_code'] or 'نامشخص')}\n"
            f"🗓 اولین مشاهده: {escape(first_seen)}\n"
            f"🚀 اولین Start: {escape(started)}\n"
            f"🕓 آخرین فعالیت: {escape(last_seen)}\n"
            f"🔁 Start: {profile['start_count']} · تعامل: {profile['interaction_count']}\n"
            f"📦 تعداد کل آگهی‌ها: <b>{profile['ad_count']}</b>\n"
            f"📎 فایل‌های پیوست: <b>{attachment_count}</b>"
        )
        for owner_id in settings.owner_id_set:
            try:
                await bot.send_message(owner_id, notice, parse_mode="HTML")
            except Exception:
                log.debug("Could not send listing profile notice to owner %s", owner_id)
    except Exception:
        log.exception("Could not build owner notice for listing %s", ad_id)


async def begin_search(message: Message, state: FSMContext, db) -> None:
    language = await get_user_language(db, message.from_user.id)
    await state.clear()
    await state.set_state(SearchForm.query)
    await message.answer(
        "🔎 <b>SEARCH LISTINGS</b>\n\nSend a keyword to search approved listings."
        if language == "en" else
        "🔎 <b>جست‌وجوی آگهی‌ها</b>\n\nکلمه یا موضوع موردنظرت رو بفرست تا آگهی‌های تأییدشده رو پیدا کنم.",
        parse_mode="HTML",
    )


def browse_keyboard(ad_id: int, page: int, total: int, language: str, media_count: int):
    rows = []
    if media_count:
        rows.append([InlineKeyboardButton(
            text="📎 مشاهده فایل‌ها" if language == "fa" else "📎 View attachments",
            callback_data=f"browse:media:{ad_id}",
        )])
    rows.extend(contact_keyboard("", ad_id, language).inline_keyboard)
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"browse:page:{page-1}"))
    nav.append(InlineKeyboardButton(text=f"{page+1}/{max(total,1)}", callback_data="browse:noop"))
    if page + 1 < total:
        nav.append(InlineKeyboardButton(text="➡️", callback_data=f"browse:page:{page+1}"))
    rows.append(nav)
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def render_browse_page(target: Message, db, language: str, page: int = 0, edit: bool = False):
    total = await count_approved_ads(db)
    if total == 0:
        text = "No approved listings found yet. ✨" if language == "en" else "فعلاً آگهی تأییدشده‌ای وجود نداره. ✨"
        if edit:
            await target.edit_text(text, reply_markup=None)
        else:
            await target.answer(text)
        return
    page = max(0, min(page, total - 1))
    rows = await get_latest_approved_ads(db, 1, page)
    if not rows:
        return
    ad = rows[0]
    items = decode_media_items(ad)
    text = (
        f"🌈 <b>ARYASHOP · #{ad['id']}</b>\n"
        f"<i>{page+1} / {total}</i>\n\n"
        f"{escape(ad['body'][:3000])}\n\n"
        + (f"📎 {len(items)} attachment(s)" if language == "en" else f"📎 {len(items)} فایل پیوست")
    )
    markup = browse_keyboard(ad["id"], page, total, language, len(items))
    if edit:
        await target.edit_text(text, parse_mode="HTML", reply_markup=markup)
    else:
        await target.answer(text, parse_mode="HTML", reply_markup=markup)


async def show_latest_ads(target: Message, db, language: str) -> None:
    await render_browse_page(target, db, language)


@router.callback_query(F.data.startswith("browse:page:"))
async def browse_page_callback(callback: CallbackQuery, db):
    language = await get_user_language(db, callback.from_user.id)
    try:
        page = int(callback.data.rsplit(":", 1)[1])
    except ValueError:
        await callback.answer("Invalid page.", show_alert=True)
        return
    await callback.answer()
    await render_browse_page(callback.message, db, language, page, edit=True)


@router.callback_query(F.data == "browse:noop")
async def browse_noop(callback: CallbackQuery):
    await callback.answer()


@router.callback_query(F.data.startswith("browse:media:"))
async def browse_media_callback(callback: CallbackQuery, db):
    try:
        ad_id = int(callback.data.rsplit(":", 1)[1])
    except ValueError:
        await callback.answer("Invalid listing.", show_alert=True)
        return
    ad = await get_ad(db, ad_id)
    if not ad or ad["status"] != "approved":
        await callback.answer("This listing is unavailable.", show_alert=True)
        return
    items = decode_media_items(ad)
    if not items:
        await callback.answer("No attachments.", show_alert=True)
        return
    await callback.answer()
    await send_media_items(callback.bot, callback.message.chat.id, items)


async def show_search_results(target: Message, db, query: str, language: str) -> None:
    results = await search_approved_ads(db, query, 5)
    if target.from_user:
        try:
            await log_user_event(
                db, target.from_user.id, "search", "search_performed",
                {"query_length": len(query), "result_count": len(results)},
            )
        except Exception:
            log.debug("Could not record search event for user %s", target.from_user.id)
    await send_listing_results(target, results, language)


@router.callback_query(F.data == "menu:search")
async def search_menu(callback: CallbackQuery, state: FSMContext, db) -> None:
    language = await get_user_language(db, callback.from_user.id)
    await state.clear()
    await state.set_state(SearchForm.query)
    await callback.answer()
    await callback.message.answer(
        "🔎 Send a keyword to search approved listings."
        if language == "en" else
        "🔎 یه کلمه برای جست‌وجو بین آگهی‌های تأییدشده بفرست."
    )


@router.message(Command("search"))
async def search_command(message: Message, state: FSMContext, db) -> None:
    parts = (message.text or "").split(maxsplit=1)
    language = await get_user_language(db, message.from_user.id)
    if len(parts) == 1:
        await begin_search(message, state, db)
        return
    await show_search_results(message, db, parts[1], language)


@router.message(SearchForm.query, F.text)
async def search_query(message: Message, state: FSMContext, db) -> None:
    language = await get_user_language(db, message.from_user.id)
    query = message.text.strip()
    await state.clear()
    if len(query) < 2:
        await message.answer("Enter at least 2 characters.")
        return
    await show_search_results(message, db, query, language)


async def send_my_ads(target: Message, user_id: int, db) -> None:
    rows = await get_user_ads(db, user_id)
    language = await get_user_language(db, user_id)
    if not rows:
        await target.answer(t(language, "no_ads"))
        return
    labels = {
        "pending": "🕒 Pending" if language == "en" else "🕒 در انتظار",
        "approved": "✅ Approved" if language == "en" else "✅ تأییدشده",
        "rejected": "⛔ Rejected" if language == "en" else "⛔ ردشده",
        "expired": "⌛ Expired" if language == "en" else "⌛ منقضی",
    }
    lines = []
    for row in rows:
        lines.append(
            f"📦 <b>#{row['id']}</b> · {labels.get(row['status'], row['status'])}\n"
            f"{escape(row['body'][:100])}"
        )
        rejection_reason = row["rejection_reason"]
        if row["status"] == "rejected" and rejection_reason:
            reason_label = "Reason" if language == "en" else "دلیل"
            lines.append(f"   📝 <b>{reason_label}:</b> {escape(rejection_reason[:500])}")
    title = "YOUR LISTINGS" if language == "en" else "آگهی‌های شما"
    await target.answer(
        f"✨ <b>{title}</b>\n\n" + "\n\n".join(lines),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "menu:myads")
async def my_ads(callback: CallbackQuery, db) -> None:
    await callback.answer()
    await send_my_ads(callback.message, callback.from_user.id, db)


@router.message(Command("myads"))
async def my_ads_command(message: Message, db) -> None:
    await send_my_ads(message, message.from_user.id, db)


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
        inbox = await callback.bot.send_message(
            ad["user_id"],
            f"💬 <b>New Aryashop inquiry · Listing #{ad_id}</b>\n"
            f"From: {escape(sender_label)}\n\n"
            "Reply directly to this message to send your response through Aryashop.",
            parse_mode="HTML",
        )
        await create_contact_thread(
            db, ad["user_id"], inbox.message_id, ad_id, ad["user_id"], callback.from_user.id
        )
        await callback.answer("The advertiser has been notified.")
    except Exception:
        await callback.answer(
            "The advertiser must start the bot before private contact can be relayed.",
            show_alert=True,
        )


@router.message(F.reply_to_message, F.chat.type == "private")
async def relay_advertiser_reply(message: Message, db) -> None:
    thread = await get_contact_thread(
        db, message.chat.id, message.reply_to_message.message_id
    )
    if not thread:
        from app.handlers.support import relay_support_reply
        await relay_support_reply(message, db)
        return
    sender_id = message.from_user.id
    if sender_id == thread["advertiser_id"]:
        recipient_id = thread["interested_user_id"]
        recipient_label = "Advertiser reply"
    elif sender_id == thread["interested_user_id"]:
        recipient_id = thread["advertiser_id"]
        recipient_label = "Listing inquiry"
    else:
        return
    if not message.text or len(message.text) > 3000:
        await message.answer("Please reply with a text message up to 3000 characters.")
        return
    try:
        forwarded = await message.bot.send_message(
            recipient_id,
            f"💬 <b>{recipient_label} · Listing #{thread['ad_id']}</b>\n\n{escape(message.text)}",
            parse_mode="HTML",
        )
        await create_contact_thread(
            db, recipient_id, forwarded.message_id, thread["ad_id"],
            thread["advertiser_id"], thread["interested_user_id"],
        )
        await log_user_event(
            db, sender_id, "contact", "message_relayed",
            {"ad_id": thread["ad_id"]},
        )
        await message.answer("✅ Your reply was delivered through Aryashop.")
    except Exception:
        await message.answer("Could not deliver the reply. The other user may have blocked the bot.")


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
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🚩 Open reports", callback_data="admin:reports", style="primary")
    ]])
    await bot.send_message(
        staff_id,
        f"🚩 <b>New report #{report_id}</b> for listing #{ad_id}",
        parse_mode="HTML",
        reply_markup=keyboard,
    )
