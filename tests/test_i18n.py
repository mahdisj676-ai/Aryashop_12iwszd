from app.i18n import LANGUAGES, LANGUAGE_NAMES, normalize_language, t
from app.keyboards import language_keyboard, persistent_menu


def test_all_six_languages_have_core_menu_translations():
    keys = ("welcome", "tagline", "browse", "post", "my_ads", "search", "support", "language", "help", "categories", "favorites")
    for language in LANGUAGES:
        for key in keys:
            assert t(language, key)
        assert language in LANGUAGE_NAMES


def test_language_normalization_handles_telegram_locale_variants():
    assert normalize_language("tr-TR") == "tr"
    assert normalize_language("ar") == "ar"
    assert normalize_language("fr") == "fa"
    assert normalize_language(None) == "fa"


def test_language_keyboard_contains_all_supported_languages():
    markup = language_keyboard()
    texts = {button.text for row in markup.inline_keyboard for button in row}
    assert texts == set(LANGUAGE_NAMES.values())


def test_persistent_menu_is_localized_for_all_languages():
    for language in LANGUAGES:
        markup = persistent_menu(language=language)
        texts = {button.text for row in markup.keyboard for button in row}
        assert t(language, "browse") in texts
        assert t(language, "post") in texts
        assert t(language, "my_ads") in texts
        assert t(language, "language") in texts
