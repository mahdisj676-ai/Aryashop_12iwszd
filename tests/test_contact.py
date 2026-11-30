import pytest

from app.database import SCHEMA
from app.handlers.ads import normalize_public_contact


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("@Dixon_thekiller4", "@Dixon_thekiller4"),
        ("Dixon_thekiller4", "@Dixon_thekiller4"),
        ("https://t.me/Dixon_thekiller4", "@Dixon_thekiller4"),
        ("t.me/Dixon_thekiller4", "@Dixon_thekiller4"),
        ("  @Dixon_thekiller4  ", "@Dixon_thekiller4"),
    ],
)
def test_normalize_public_contact_accepts_valid_usernames(raw, expected):
    assert normalize_public_contact(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "@abcd",
        "@bad-name",
        "@bad.name",
        "@two words",
        "@@doubleat",
        "https://t.me/+invite-code",
    ],
)
def test_normalize_public_contact_rejects_invalid_usernames(raw):
    assert normalize_public_contact(raw) is None


def test_existing_ads_table_gets_public_contact_migration():
    assert "ALTER TABLE ads ADD COLUMN IF NOT EXISTS public_contact TEXT;" in SCHEMA
