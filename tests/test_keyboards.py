from app.keyboards import (
    admin_dashboard,
    main_menu,
    media_step_keyboard,
    moderation_keyboard,
    rejection_cancel_keyboard,
    support_cancel_keyboard,
    support_ticket_keyboard,
)


def all_buttons(markup):
    return [button for row in markup.inline_keyboard for button in row]


def test_main_menu_has_color_styles_search_and_support():
    buttons = all_buttons(main_menu(is_admin=True, language="en"))
    texts = {button.text for button in buttons}
    assert "🪄 Create listing" in texts
    assert "🔎 Explore" in texts
    assert "💬 Support" in texts
    assert "👑 Admin dashboard" in texts
    assert {button.style for button in buttons if button.style} <= {
        "primary", "success", "danger"
    }


def test_persian_menu_is_localized():
    buttons = all_buttons(main_menu(is_admin=False, language="fa"))
    texts = {button.text for button in buttons}
    assert "🪄 ثبت آگهی" in texts
    assert "🔎 جست‌وجو" in texts
    assert "📦 آگهی‌های من" in texts
    assert "💬 پشتیبانی" in texts


def test_admin_and_moderation_keyboards_build():
    assert all_buttons(admin_dashboard())
    assert all_buttons(moderation_keyboard(42))
    assert all_buttons(media_step_keyboard(has_media=True, language="fa"))
    assert all_buttons(rejection_cancel_keyboard())
    assert all_buttons(support_cancel_keyboard())
    assert all_buttons(support_ticket_keyboard(21))
