from types import SimpleNamespace

from aiogram.types import CallbackQuery, Message

from app.main import unwrap_update_event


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
