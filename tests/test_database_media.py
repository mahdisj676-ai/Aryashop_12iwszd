from app.database import decode_media_items


def test_decode_multiple_json_media_items():
    row = {
        "media_items": '[{"type":"photo","file_id":"photo-1"},{"type":"video","file_id":"video-1"}]',
        "media_type": None,
        "media_file_id": None,
    }
    assert decode_media_items(row) == [
        {"type": "photo", "file_id": "photo-1"},
        {"type": "video", "file_id": "video-1"},
    ]


def test_decode_legacy_single_media_row():
    row = {
        "media_items": "[]",
        "media_type": "photo",
        "media_file_id": "legacy-photo",
    }
    assert decode_media_items(row) == [
        {"type": "photo", "file_id": "legacy-photo"}
    ]


def test_decode_empty_media():
    row = {
        "media_items": "[]",
        "media_type": None,
        "media_file_id": None,
    }
    assert decode_media_items(row) == []
