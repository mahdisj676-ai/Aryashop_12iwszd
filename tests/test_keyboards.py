from app.keyboards import (
    admin_dashboard,
    main_menu,
    media_step_keyboard,
    moderation_keyboard,
    persistent_menu,
    phone_request_keyboard,
    rejection_cancel_keyboard,
    support_cancel_keyboard,
    support_ticket_keyboard,
)


def all_inline_buttons(markup):
    return [button for row in markup.inline_keyboard for button in row]


def all_reply_buttons(markup):
    return [button for row in markup.keyboard for button in row]


def test_main_menu_has_color_styles_search_and_support():
    buttons = all_inline_buttons(main_menu(is_admin=True, language="en"))
    texts = {button.text for button in buttons}
    assert "🪄 Create listing" in texts
    assert "🔎 Explore" in texts
    assert "💬 Support" in texts
    assert "👑 Admin dashboard" in texts
    assert {button.style for button in buttons if button.style} <= {
        "primary", "success", "danger"
    }


def test_persian_menu_is_localized():
    buttons = all_inline_buttons(main_menu(is_admin=False, language="fa"))
    texts = {button.text for button in buttons}
    assert "🪄 ثبت آگهی" in texts
    assert "🔎 جست‌وجو" in texts
    assert "📦 آگهی‌های من" in texts
    assert "💬 پشتیبانی" in texts


def test_persistent_reply_menu_has_sticky_styled_actions():
    markup = persistent_menu(is_admin=True, language="fa")
    buttons = all_reply_buttons(markup)
    texts = {button.text for button in buttons}
    assert markup.is_persistent is True
    assert markup.resize_keyboard is True
    assert "🛍 مشاهده آگهی‌ها" in texts
    assert "➕ ثبت آگهی" in texts
    assert "📦 آگهی‌های من" in texts
    assert "💬 پشتیبانی" in texts
    assert "👑 پنل مدیریت" in texts
    assert {button.style for button in buttons if button.style} <= {
        "primary", "success", "danger"
    }


def test_persistent_reply_menu_has_english_labels():
    buttons = all_reply_buttons(persistent_menu(is_admin=False, language="en"))
    texts = {button.text for button in buttons}
    assert "🛍 Browse listings" in texts
    assert "➕ Create listing" in texts
    assert "💬 Support" in texts


def test_admin_and_moderation_keyboards_build():
    assert all_inline_buttons(admin_dashboard())
    assert all_inline_buttons(moderation_keyboard(42))
    assert all_inline_buttons(media_step_keyboard(has_media=True, language="fa"))
    assert all_inline_buttons(rejection_cancel_keyboard())
    assert all_inline_buttons(support_cancel_keyboard())
    assert all_inline_buttons(support_ticket_keyboard(21))



def test_persistent_menu_layout_is_compact_for_mobile():
    markup = persistent_menu(is_admin=True, language="fa")
    row_sizes = [len(row) for row in markup.keyboard]
    assert row_sizes == [1, 2, 2, 2, 1]


def test_user_management_buttons_are_owner_only():
    owner_buttons = all_inline_buttons(admin_dashboard(is_owner=True))
    staff_buttons = all_inline_buttons(admin_dashboard(is_owner=False))
    owner_callbacks = {button.callback_data for button in owner_buttons}
    staff_callbacks = {button.callback_data for button in staff_buttons}
    assert "admin:users:0" in owner_callbacks
    assert "admin:activity:all:0" in owner_callbacks
    assert "admin:users:0" not in staff_callbacks
    assert "admin:activity:all:0" not in staff_callbacks



def test_phone_verification_button_requests_telegram_contact():
    buttons = all_reply_buttons(phone_request_keyboard("fa"))
    assert len(buttons) == 1
    assert buttons[0].request_contact is True



def test_removed_category_and_saved_ads_buttons_are_not_in_menus():
    for language in ("fa", "en", "tr", "ar", "de", "ru"):
        inline = {b.text for b in all_inline_buttons(main_menu(language=language))}
        reply = {b.text for b in all_reply_buttons(persistent_menu(language=language))}
        combined = " ".join(inline | reply)
        assert "Favorites" not in combined
        assert "ذخیره‌شده‌ها" not in combined
        assert "Categories" not in combined
        assert "دسته‌بندی‌ها" not in combined
