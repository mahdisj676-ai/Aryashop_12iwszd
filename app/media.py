from aiogram import Bot


async def send_media_items(bot: Bot, chat_id: int | str, items: list[dict]) -> list[int]:
    """Send each stored Telegram file and return every resulting message ID."""
    sent_ids: list[int] = []
    for item in items:
        kind = item.get("type")
        file_id = item.get("file_id")
        if not kind or not file_id:
            continue
        if kind == "photo":
            sent = await bot.send_photo(chat_id, file_id)
        elif kind == "video":
            sent = await bot.send_video(chat_id, file_id)
        elif kind == "document":
            sent = await bot.send_document(chat_id, file_id)
        elif kind == "animation":
            sent = await bot.send_animation(chat_id, file_id)
        elif kind == "audio":
            sent = await bot.send_audio(chat_id, file_id)
        elif kind == "voice":
            sent = await bot.send_voice(chat_id, file_id)
        else:
            continue
        sent_ids.append(sent.message_id)
    return sent_ids
