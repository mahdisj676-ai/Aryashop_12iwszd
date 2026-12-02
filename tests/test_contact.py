from app.database import SCHEMA
from app.handlers.ads import AdForm, telegram_public_contact


def test_public_contact_comes_from_telegram_profile_only():
    assert telegram_public_contact("Dixon_thekiller4") == "@Dixon_thekiller4"
    assert telegram_public_contact(None) is None
    assert telegram_public_contact("") is None


def test_listing_form_has_no_free_text_contact_state():
    assert not hasattr(AdForm, "contact")


def test_schema_keeps_public_contact_and_phone_verification_timestamp():
    assert "ALTER TABLE ads ADD COLUMN IF NOT EXISTS public_contact TEXT;" in SCHEMA
    assert "ALTER TABLE users ADD COLUMN IF NOT EXISTS phone_verified_at TIMESTAMPTZ;" in SCHEMA
