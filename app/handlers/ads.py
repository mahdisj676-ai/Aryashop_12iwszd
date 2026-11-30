from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from app.database import create_ad, ensure_user, get_ad

router = Router()

BLOCKED_TERMS = (
    "password", "login code", "recovery code", "session string",
    "رمز عبور", "کد ورود", "کد تایید", "کد تأیید", "سشن"
)


class AdForm(StatesGroup):
    body = State()
    media = State()
    contact = State()


@router.message(Command("newad"))
async def new_ad(message: Message, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(AdForm.body)
    await message.answer("متن آگهی را بفرست. آگهی‌های مشکوک یا مربوط به فروش حساب و اطلاعات ورود پذیرفته نمی‌شوند.")


@router.message(AdForm.body, F.text)
async def ad_body(message: Message, state: FSMContext) -> None:
    body = message.text.strip()
    if len(body) < 10 or len(body) > 3000:
        await message.answer("متن آگهی باید بین ۱۰ تا ۳۰۰۰ کاراکتر باشد.")
        return
    lowered = body.casefold()
    if any(term in lowered for term in BLOCKED_TERMS):
        await state.clear()
        await message.answer("این متن به‌دلیل احتمال انتشار اطلاعات ورود یا موارد ناامن پذیرفته نشد.")
        return
    await state.update_data(body=body, media_type=None, media_file_id=None)
    await state.set_state(AdForm.media)
    await message.answer("یک عکس یا ویدئو بفرست، یا برای رد کردن این مرحله /skip را ارسال کن.")


@router.message(AdForm.media, Command("skip"))
async def skip_media(message: Message, state: FSMContext) -> None:
    await state.set_state(AdForm.contact)
    await message.answer("نام کاربری عمومی تماس را بفرست (مثلاً @example) یا /skip را بزن.")


@router.message(AdForm.media, F.photo)
async def ad_photo(message: Message, state: FSMContext) -> None:
    await state.update_data(media_type="photo", media_file_id=message.photo[-1].file_id)
    await state.set_state(AdForm.contact)
    await message.answer("نام کاربری عمومی تماس را بفرست (مثلاً @example) یا /skip را بزن.")


@router.message(AdForm.media, F.video)
async def ad_video(message: Message, state: FSMContext) -> None:
    await state.update_data(media_type="video", media_file_id=message.video.file_id)
    await state.set_state(AdForm.contact)
    await message.answer("نام کاربری عمومی تماس را بفرست (مثلاً @example) یا /skip را بزن.")


@router.message(AdForm.media)
async def unsupported_media(message: Message) -> None:
    await message.answer("فعلاً فقط عکس و ویدئو پشتیبانی می‌شود؛ /skip را بزن یا یکی از این دو را بفرست.")


@router.message(AdForm.contact, Command("skip"))
@router.message(AdForm.contact, F.text)
async def ad_contact(message: Message, state: FSMContext, db) -> None:
    contact = None
    if message.text and message.text != "/skip":
        contact = message.text.strip()
        if not contact.startswith("@") or len(contact) < 5:
            await message.answer("نام کاربری باید با @ شروع شود؛ یا /skip را بزن.")
            return

    data = await state.get_data()
    await ensure_user(db, message.from_user.id, message.from_user.username)
    ad_id = await create_ad(
        db,
        message.from_user.id,
        data["body"],
        data.get("media_type"),
        data.get("media_file_id"),
        contact,
    )
    await state.clear()
    await message.answer(
        f"آگهی شما با شماره {ad_id} برای بررسی مدیران ارسال شد. "
        "پس از تأیید، در کانال‌های فعال منتشر می‌شود."
    )

    from app.database import get_staff_ids
    from app.config import settings
    from app.keyboards import moderation_keyboard

    staff_ids = await get_staff_ids(db, settings.owner_id_set)
    for staff_id in staff_ids:
        try:
            await message.bot.send_message(
                staff_id,
                f"آگهی جدید #{ad_id}\n\n{data['body']}",
                reply_markup=moderation_keyboard(ad_id),
            )
        except Exception:
            continue


@router.message(Command("contact"))
async def contact_advertiser(message: Message, db) -> None:
    parts = (message.text or "").split(maxsplit=2)
    if len(parts) < 3 or not parts[1].isdigit():
        await message.answer("روش استفاده: /contact شماره_آگهی پیام")
        return
    ad = await get_ad(db, int(parts[1]))
    if not ad or ad["status"] != "approved":
        await message.answer("این آگهی در دسترس نیست.")
        return
    if ad["user_id"] == message.from_user.id:
        await message.answer("این آگهی متعلق به خودت است.")
        return
    sender = message.from_user.username
    sender_label = f"@{sender}" if sender else f"کاربر {message.from_user.id}"
    try:
        await message.bot.send_message(
            ad["user_id"],
            f"پیام درباره آگهی #{ad['id']} از {sender_label}:\n\n{parts[2]}",
        )
        await message.answer("پیامت برای آگهی‌دهنده ارسال شد.")
    except Exception:
        await message.answer("ارسال پیام ممکن نشد؛ آگهی‌دهنده باید ابتدا ربات را Start کند.")
