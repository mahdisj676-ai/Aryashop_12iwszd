from aiogram import Bot


async def send_media_items(
    bot: Bot,
    chat_id: int | str,
    items: list[dict],
    caption: str | None = None,
) -> list[int]:
    """Send stored Telegram media and return every successful message ID."""
    sent_ids: list[int] = []
    caption_pending = caption
    for item in items:
        kind = item.get("type")
        file_id = item.get("file_id")
        if not kind or not file_id:
            continue
        extra = {}
        if caption_pending:
            extra = {"caption": caption_pending, "parse_mode": "HTML"}
        try:
            if kind == "photo":
                sent = await bot.send_photo(chat_id, file_id, **extra)
            elif kind == "video":
                sent = await bot.send_video(chat_id, file_id, **extra)
            elif kind == "document":
                sent = await bot.send_document(chat_id, file_id, **extra)
            elif kind == "animation":
                sent = await bot.send_animation(chat_id, file_id, **extra)
            elif kind == "audio":
                sent = await bot.send_audio(chat_id, file_id, **extra)
            elif kind == "voice":
                sent = await bot.send_voice(chat_id, file_id, **extra)
            else:
                continue
            sent_ids.append(sent.message_id)
            caption_pending = None
        except Exception:
            # Continue with other attachments; callers can still publish the listing text.
            continue
    return sent_ids
