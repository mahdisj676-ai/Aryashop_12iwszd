from types import SimpleNamespace

from app.telemetry import classify_interaction


def test_start_command_is_classified_without_storing_payload():
    event = SimpleNamespace(
        from_user=SimpleNamespace(id=42),
        chat=SimpleNamespace(type="private"),
        text="/start secret-payload",
    )
    result = classify_interaction(event)
    assert result == ("account", "start", {"kind": "command", "command": "/start"}, True)


def test_message_body_is_not_in_activity_details():
    event = SimpleNamespace(
        from_user=SimpleNamespace(id=42),
        chat=SimpleNamespace(type="private"),
        text="This is a private message and must not be logged",
        content_type="text",
    )
    result = classify_interaction(event)
    assert result == ("interaction", "message_received", {"kind": "text"}, False)
    assert "private message" not in repr(result)


def test_admin_callback_is_categorized_and_keeps_only_object_id():
    event = SimpleNamespace(
        from_user=SimpleNamespace(id=42),
        message=SimpleNamespace(chat=SimpleNamespace(type="private")),
        data="admin:user:12345",
    )
    result = classify_interaction(event)
    assert result == (
        "admin",
        "admin:user",
        {"kind": "callback", "route": "admin:user", "object_id": 12345},
        False,
    )


def test_group_messages_are_not_logged_as_user_activity():
    event = SimpleNamespace(
        from_user=SimpleNamespace(id=42),
        chat=SimpleNamespace(type="group"),
        text="/start",
    )
    assert classify_interaction(event) is None


def test_persian_reply_keyboard_action_is_categorized():
    event = SimpleNamespace(
        from_user=SimpleNamespace(id=42),
        chat=SimpleNamespace(type="private"),
        text="🛍 مشاهده آگهی‌ها",
    )
    result = classify_interaction(event)
    assert result == ("browse", "menu:browse", {"kind": "reply_menu", "item": "browse"}, False)


def test_activity_schema_contains_user_profile_and_log_tables():
    from app.database import SCHEMA

    assert "CREATE TABLE IF NOT EXISTS activity_logs" in SCHEMA
    assert "first_name TEXT" in SCHEMA
    assert "first_seen_at TIMESTAMPTZ" in SCHEMA
    assert "last_seen_at TIMESTAMPTZ" in SCHEMA
    assert "started_at TIMESTAMPTZ" in SCHEMA
    assert "interaction_count BIGINT" in SCHEMA



def test_categories_and_favorites_menu_actions_are_categorized():
    categories = SimpleNamespace(
        from_user=SimpleNamespace(id=42),
        chat=SimpleNamespace(type="private"),
        text="🗂 دسته‌بندی‌ها",
        content_type="text",
    )
    favorites = SimpleNamespace(
        from_user=SimpleNamespace(id=42),
        chat=SimpleNamespace(type="private"),
        text="⭐ ذخیره‌شده‌ها",
        content_type="text",
    )
    assert classify_interaction(categories) == (
        "browse", "menu:categories",
        {"kind": "reply_menu", "item": "categories"}, False,
    )
    assert classify_interaction(favorites) == (
        "browse", "menu:favorites",
        {"kind": "reply_menu", "item": "favorites"}, False,
    )
