from app.moderation import listing_rejection_reason, normalize_filter_text


def test_persian_text_normalization_handles_arabic_letter_variants():
    assert normalize_filter_text("ي ك") == "ی ک"


def test_clear_profanity_is_rejected():
    assert listing_rejection_reason("این متن حاوی فحش مادرجنده است") == "profanity"


def test_credential_phrases_are_rejected():
    assert listing_rejection_reason("Please send your login code here") == "credentials"


def test_normal_listing_text_is_not_flagged():
    assert listing_rejection_reason("گوشی سالم با قیمت مناسب و ارسال سریع") is None
