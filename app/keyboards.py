from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def moderation_keyboard(ad_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ تأیید", callback_data=f"ad:approve:{ad_id}"),
                InlineKeyboardButton(text="❌ رد", callback_data=f"ad:reject:{ad_id}"),
            ]
        ]
    )
