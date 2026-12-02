import asyncio
from types import SimpleNamespace

from aiogram.types import CallbackQuery, Message

from app.main import PHONE_MESSAGES, notify_owners_phone_shared, unwrap_update_event


def test_unwrap_update_event_extracts_private_message():
    message = SimpleNamespace(from_user=SimpleNamespace(id=123))
    update = SimpleNamespace(message=message, edited_message=None, callback_query=None)
    assert unwrap_update_event(update) is message


def test_unwrap_update_event_extracts_callback_query():
    callback = SimpleNamespace(from_user=SimpleNamespace(id=123))
    update = SimpleNamespace(message=None, edited_message=None, callback_query=callback)
    assert unwrap_update_event(update) is callback


def test_unwrap_update_event_accepts_direct_message_or_callback():
    message = Message.model_construct()
    callback = CallbackQuery.model_construct()
    assert unwrap_update_event(message) is message
    assert unwrap_update_event(callback) is callback


class FakeBot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, parse_mode=None):
        self.sent.append((chat_id, text, parse_mode))


def test_shared_phone_is_sent_only_to_configured_owners_and_escaped():
    bot = FakeBot()
    user = SimpleNamespace(
        id=12345,
        first_name="<Ali>",
        last_name="Test",
        username="user_name",
    )

    delivered = asyncio.run(
        notify_owners_phone_shared(
            bot, user, "+989121234567", owner_ids={9001, 9002}
        )
    )

    assert delivered is True
    assert {item[0] for item in bot.sent} == {9001, 9002}
    assert all("<code>+989121234567</code>" in item[1] for item in bot.sent)
    assert all("&lt;Ali&gt;" in item[1] for item in bot.sent)
    assert all(item[2] == "HTML" for item in bot.sent)


def test_shared_phone_is_not_sent_when_no_owner_is_configured():
    bot = FakeBot()
    user = SimpleNamespace(
        id=12345, first_name="Ali", last_name=None, username=None
    )

    delivered = asyncio.run(
        notify_owners_phone_shared(bot, user, "+989121234567", owner_ids=[])
    )

    assert delivered is False
    assert bot.sent == []


def test_verification_prompt_uses_real_line_breaks():
    prompt = PHONE_MESSAGES["fa"]["prompt"]
    assert "\\n" in prompt
    assert "\\\\n" not in prompt


def test_owner_phone_notice_uses_real_line_breaks():
    bot = FakeBot()
    user = SimpleNamespace(
        id=12345, first_name="Ali", last_name=None, username=None
    )

    delivered = asyncio.run(
        notify_owners_phone_shared(bot, user, "+989121234567", owner_ids=[9001])
    )

    assert delivered is True
    notice = bot.sent[0][1]
    assert "\\n" in notice
    assert "\\\\n" not in notice
