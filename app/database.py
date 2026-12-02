import json
import asyncpg

from app.i18n import LANGUAGES


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id BIGINT PRIMARY KEY,
    username TEXT,
    language TEXT NOT NULL DEFAULT 'fa',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE users ADD COLUMN IF NOT EXISTS first_name TEXT;
ALTER TABLE users ADD COLUMN IF NOT EXISTS last_name TEXT;
ALTER TABLE users ADD COLUMN IF NOT EXISTS language_code TEXT;
ALTER TABLE users ADD COLUMN IF NOT EXISTS first_seen_at TIMESTAMPTZ;
ALTER TABLE users ADD COLUMN IF NOT EXISTS last_seen_at TIMESTAMPTZ;
ALTER TABLE users ADD COLUMN IF NOT EXISTS started_at TIMESTAMPTZ;
ALTER TABLE users ADD COLUMN IF NOT EXISTS start_count BIGINT NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN IF NOT EXISTS interaction_count BIGINT NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN IF NOT EXISTS phone_verified_at TIMESTAMPTZ;
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_blocked BOOLEAN NOT NULL DEFAULT FALSE;
UPDATE users SET first_seen_at = created_at WHERE first_seen_at IS NULL;
UPDATE users SET last_seen_at = created_at WHERE last_seen_at IS NULL;
ALTER TABLE users ALTER COLUMN first_seen_at SET DEFAULT NOW();
ALTER TABLE users ALTER COLUMN first_seen_at SET NOT NULL;
ALTER TABLE users ALTER COLUMN last_seen_at SET DEFAULT NOW();
ALTER TABLE users ALTER COLUMN last_seen_at SET NOT NULL;

CREATE TABLE IF NOT EXISTS activity_logs (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(user_id) ON DELETE SET NULL,
    category TEXT NOT NULL,
    action TEXT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS users_last_seen_idx ON users(last_seen_at DESC);
CREATE INDEX IF NOT EXISTS users_username_lower_idx ON users(LOWER(username));
CREATE INDEX IF NOT EXISTS activity_logs_created_idx ON activity_logs(created_at DESC);
CREATE INDEX IF NOT EXISTS activity_logs_category_created_idx ON activity_logs(category, created_at DESC);
CREATE INDEX IF NOT EXISTS activity_logs_user_created_idx ON activity_logs(user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS roles (
    user_id BIGINT PRIMARY KEY REFERENCES users(user_id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('admin', 'moderator', 'channel_manager', 'user'))
);

CREATE TABLE IF NOT EXISTS channels (
    channel_id TEXT PRIMARY KEY,
    title TEXT,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    added_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ads (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(user_id),
    body TEXT NOT NULL,
    media_type TEXT,
    media_file_id TEXT,
    public_contact TEXT,
    status TEXT NOT NULL DEFAULT 'pending'
      CHECK (status IN ('pending', 'approved', 'rejected', 'expired')),
    reviewed_by BIGINT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL DEFAULT (NOW() + INTERVAL '7 days')
);

ALTER TABLE ads ADD COLUMN IF NOT EXISTS public_contact TEXT;
ALTER TABLE ads ADD COLUMN IF NOT EXISTS media_items JSONB NOT NULL DEFAULT '[]'::jsonb;
ALTER TABLE ads ADD COLUMN IF NOT EXISTS rejection_reason TEXT;
ALTER TABLE ads ADD COLUMN IF NOT EXISTS category TEXT NOT NULL DEFAULT 'other';
ALTER TABLE ads ADD COLUMN IF NOT EXISTS bumped_at TIMESTAMPTZ;
ALTER TABLE ads ADD COLUMN IF NOT EXISTS featured_until TIMESTAMPTZ;

CREATE TABLE IF NOT EXISTS favorites (
    user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    ad_id BIGINT NOT NULL REFERENCES ads(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY(user_id, ad_id)
);

CREATE TABLE IF NOT EXISTS ad_publications (
    id BIGSERIAL PRIMARY KEY,
    ad_id BIGINT NOT NULL REFERENCES ads(id) ON DELETE CASCADE,
    channel_id TEXT NOT NULL,
    message_id BIGINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS contact_threads (
    chat_id BIGINT NOT NULL,
    inbox_message_id BIGINT NOT NULL,
    ad_id BIGINT NOT NULL REFERENCES ads(id) ON DELETE CASCADE,
    advertiser_id BIGINT NOT NULL REFERENCES users(user_id),
    interested_user_id BIGINT NOT NULL REFERENCES users(user_id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY(chat_id, inbox_message_id)
);

ALTER TABLE contact_threads ADD COLUMN IF NOT EXISTS chat_id BIGINT;
UPDATE contact_threads SET chat_id = advertiser_id WHERE chat_id IS NULL;
ALTER TABLE contact_threads ALTER COLUMN chat_id SET NOT NULL;
ALTER TABLE contact_threads DROP CONSTRAINT IF EXISTS contact_threads_pkey;
ALTER TABLE contact_threads ADD CONSTRAINT contact_threads_pkey PRIMARY KEY(chat_id, inbox_message_id);

CREATE TABLE IF NOT EXISTS support_tickets (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(user_id),
    initial_message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed')),
    assigned_to BIGINT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS support_reply_map (
    chat_id BIGINT NOT NULL,
    message_id BIGINT NOT NULL,
    ticket_id BIGINT NOT NULL REFERENCES support_tickets(id) ON DELETE CASCADE,
    user_id BIGINT NOT NULL REFERENCES users(user_id),
    agent_id BIGINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY(chat_id, message_id)
);

CREATE TABLE IF NOT EXISTS reports (
    id BIGSERIAL PRIMARY KEY,
    ad_id BIGINT NOT NULL REFERENCES ads(id) ON DELETE CASCADE,
    reporter_id BIGINT NOT NULL REFERENCES users(user_id),
    reason TEXT NOT NULL DEFAULT 'Reported from listing',
    status TEXT NOT NULL DEFAULT 'open'
      CHECK (status IN ('open', 'reviewed', 'dismissed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(ad_id, reporter_id)
);

CREATE INDEX IF NOT EXISTS ads_status_created_idx ON ads(status, created_at DESC);
CREATE INDEX IF NOT EXISTS ads_category_created_idx ON ads(category, status, created_at DESC);
CREATE INDEX IF NOT EXISTS ads_featured_idx ON ads(featured_until DESC) WHERE featured_until IS NOT NULL;
CREATE INDEX IF NOT EXISTS favorites_user_created_idx ON favorites(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ads_expiry_idx ON ads(expires_at) WHERE status = 'approved';
CREATE INDEX IF NOT EXISTS ad_publications_ad_idx ON ad_publications(ad_id);
CREATE INDEX IF NOT EXISTS reports_status_idx ON reports(status, created_at DESC);
CREATE INDEX IF NOT EXISTS contact_threads_advertiser_idx ON contact_threads(advertiser_id, created_at DESC);
CREATE INDEX IF NOT EXISTS support_tickets_status_idx ON support_tickets(status, updated_at DESC);
CREATE INDEX IF NOT EXISTS support_reply_map_ticket_idx ON support_reply_map(ticket_id);
"""


async def create_pool(database_url: str) -> asyncpg.Pool:
    pool = await asyncpg.create_pool(database_url, min_size=2, max_size=20)
    async with pool.acquire() as conn:
        await conn.execute(SCHEMA)
    return pool


async def ensure_user(pool: asyncpg.Pool, user_id: int, username: str | None) -> None:
    await pool.execute(
        """
        INSERT INTO users(user_id, username) VALUES($1, $2)
        ON CONFLICT(user_id) DO UPDATE SET username = EXCLUDED.username
        """,
        user_id,
        username,
    )


async def record_user_interaction(
    pool: asyncpg.Pool,
    user_id: int,
    username: str | None,
    first_name: str | None,
    last_name: str | None,
    language_code: str | None,
    category: str,
    action: str,
    details: dict,
    is_start: bool = False,
) -> tuple[bool, bool]:
    """Update a minimal public Telegram profile and append a content-free event in one DB round trip."""
    row = await pool.fetchrow(
        """
        WITH saved_user AS (
            INSERT INTO users(
                user_id, username, first_name, last_name, language_code,
                first_seen_at, last_seen_at, started_at, start_count,
                interaction_count
            )
            VALUES(
                $1, $2, $3, $4, $5, NOW(), NOW(),
                CASE WHEN $6::boolean THEN NOW() ELSE NULL END,
                CASE WHEN $6::boolean THEN 1 ELSE 0 END, 1
            )
            ON CONFLICT(user_id) DO UPDATE SET
                username = EXCLUDED.username,
                first_name = EXCLUDED.first_name,
                last_name = EXCLUDED.last_name,
                language_code = EXCLUDED.language_code,
                last_seen_at = NOW(),
                started_at = COALESCE(users.started_at, EXCLUDED.started_at),
                start_count = users.start_count + CASE WHEN $6::boolean THEN 1 ELSE 0 END,
                interaction_count = users.interaction_count + 1
            RETURNING user_id, start_count, (xmax = 0) AS is_new
        ),
        logged AS (
            INSERT INTO activity_logs(user_id, category, action, details)
            SELECT user_id, $7, $8, $9::jsonb FROM saved_user
            RETURNING id
        )
        SELECT saved_user.is_new,
               ($6::boolean AND saved_user.start_count = 1) AS first_start
        FROM saved_user CROSS JOIN logged
        """,
        user_id, username, first_name, last_name, language_code,
        is_start, category[:40], action[:80], json.dumps(details),
    )
    return bool(row["is_new"]), bool(row["first_start"])


async def log_user_event(
    pool: asyncpg.Pool,
    user_id: int,
    category: str,
    action: str,
    details: dict | None = None,
) -> None:
    await pool.execute(
        """
        INSERT INTO activity_logs(user_id, category, action, details)
        VALUES($1, $2, $3, $4::jsonb)
        """,
        user_id, category[:40], action[:80], json.dumps(details or {}),
    )


async def get_users_page(pool: asyncpg.Pool, limit: int = 8, offset: int = 0):
    return await pool.fetch(
        """
        SELECT u.user_id, u.username, u.first_name, u.last_name,
               u.created_at, u.started_at, u.last_seen_at,
               u.start_count, u.interaction_count,
               COUNT(a.id)::int AS ad_count
        FROM users u
        LEFT JOIN ads a ON a.user_id = u.user_id
        GROUP BY u.user_id
        ORDER BY u.last_seen_at DESC
        LIMIT $1 OFFSET $2
        """,
        limit, offset,
    )


async def count_users(pool: asyncpg.Pool) -> int:
    return await pool.fetchval("SELECT COUNT(*) FROM users")


async def find_user_for_admin(pool: asyncpg.Pool, identifier: str):
    value = identifier.strip()
    if value.isdigit():
        return await pool.fetchrow("SELECT * FROM users WHERE user_id = $1", int(value))
    username = value.lstrip("@").lower()
    if not username:
        return None
    return await pool.fetchrow(
        "SELECT * FROM users WHERE LOWER(username) = $1",
        username,
    )


async def get_user_admin_profile(pool: asyncpg.Pool, user_id: int):
    return await pool.fetchrow(
        """
        SELECT u.*,
               COUNT(a.id)::int AS ad_count,
               COUNT(a.id) FILTER (WHERE a.status = 'pending')::int AS pending_ads,
               COUNT(a.id) FILTER (WHERE a.status = 'approved')::int AS approved_ads,
               COUNT(a.id) FILTER (WHERE a.status = 'rejected')::int AS rejected_ads,
               COUNT(a.id) FILTER (WHERE a.status = 'expired')::int AS expired_ads,
               (SELECT COUNT(*) FROM activity_logs l WHERE l.user_id = u.user_id)::int AS event_count,
               (SELECT COUNT(*) FROM support_tickets t WHERE t.user_id = u.user_id)::int AS ticket_count
        FROM users u
        LEFT JOIN ads a ON a.user_id = u.user_id
        WHERE u.user_id = $1
        GROUP BY u.user_id
        """,
        user_id,
    )


async def get_user_ads_admin(pool: asyncpg.Pool, user_id: int, limit: int = 10):
    return await pool.fetch(
        """
        SELECT id, status, public_contact, created_at, body, expires_at
        FROM ads
        WHERE user_id = $1
        ORDER BY created_at DESC
        LIMIT $2
        """,
        user_id, limit,
    )


async def get_activity_page(
    pool: asyncpg.Pool,
    category: str = "all",
    limit: int = 10,
    offset: int = 0,
):
    if category == "all":
        return await pool.fetch(
            """
            SELECT l.id, l.user_id, l.category, l.action, l.details, l.created_at,
                   u.username, u.first_name, u.last_name
            FROM activity_logs l
            LEFT JOIN users u ON u.user_id = l.user_id
            ORDER BY l.created_at DESC
            LIMIT $1 OFFSET $2
            """,
            limit, offset,
        )
    return await pool.fetch(
        """
        SELECT l.id, l.user_id, l.category, l.action, l.details, l.created_at,
               u.username, u.first_name, u.last_name
        FROM activity_logs l
        LEFT JOIN users u ON u.user_id = l.user_id
        WHERE l.category = $1
        ORDER BY l.created_at DESC
        LIMIT $2 OFFSET $3
        """,
        category, limit, offset,
    )


async def count_activity(pool: asyncpg.Pool, category: str = "all") -> int:
    if category == "all":
        return await pool.fetchval("SELECT COUNT(*) FROM activity_logs")
    return await pool.fetchval(
        "SELECT COUNT(*) FROM activity_logs WHERE category = $1",
        category,
    )


async def is_phone_verified(pool: asyncpg.Pool, user_id: int) -> bool:
    value = await pool.fetchval(
        "SELECT phone_verified_at IS NOT NULL FROM users WHERE user_id = $1",
        user_id,
    )
    return bool(value)


async def mark_phone_verified(pool: asyncpg.Pool, user_id: int) -> None:
    await pool.execute(
        "UPDATE users SET phone_verified_at = COALESCE(phone_verified_at, NOW()) WHERE user_id = $1",
        user_id,
    )


async def is_user_blocked(pool: asyncpg.Pool, user_id: int) -> bool:
    return bool(await pool.fetchval(
        "SELECT is_blocked FROM users WHERE user_id = $1", user_id
    ))


async def set_user_blocked(pool: asyncpg.Pool, user_id: int, blocked: bool) -> None:
    await pool.execute(
        "UPDATE users SET is_blocked = $2 WHERE user_id = $1",
        user_id, blocked,
    )


async def toggle_favorite(pool: asyncpg.Pool, user_id: int, ad_id: int) -> bool:
    removed = await pool.fetchval(
        "DELETE FROM favorites WHERE user_id = $1 AND ad_id = $2 RETURNING ad_id",
        user_id, ad_id,
    )
    if removed:
        return False
    await pool.execute(
        """
        INSERT INTO favorites(user_id, ad_id) VALUES($1, $2)
        ON CONFLICT(user_id, ad_id) DO NOTHING
        """,
        user_id, ad_id,
    )
    return True


async def get_favorite_ads(pool: asyncpg.Pool, user_id: int, limit: int = 20):
    return await pool.fetch(
        """
        SELECT a.* FROM favorites f
        JOIN ads a ON a.id = f.ad_id
        WHERE f.user_id = $1 AND a.status = 'approved'
        ORDER BY f.created_at DESC LIMIT $2
        """,
        user_id, limit,
    )


async def is_favorite(pool: asyncpg.Pool, user_id: int, ad_id: int) -> bool:
    return bool(await pool.fetchval(
        "SELECT EXISTS(SELECT 1 FROM favorites WHERE user_id = $1 AND ad_id = $2)",
        user_id, ad_id,
    ))


async def get_category_ads(
    pool: asyncpg.Pool, category: str, limit: int = 1, offset: int = 0
):
    if category == "all":
        return await get_latest_approved_ads(pool, limit, offset)
    return await pool.fetch(
        """
        SELECT * FROM ads
        WHERE status = 'approved' AND category = $1
        ORDER BY CASE WHEN featured_until > NOW() THEN 0 ELSE 1 END,
                 COALESCE(bumped_at, created_at) DESC, created_at DESC
        LIMIT $2 OFFSET $3
        """,
        category, limit, offset,
    )


async def count_category_ads(pool: asyncpg.Pool, category: str) -> int:
    if category == "all":
        return await count_approved_ads(pool)
    return await pool.fetchval(
        "SELECT COUNT(*) FROM ads WHERE status = 'approved' AND category = $1",
        category,
    )


async def get_seller_profile(pool: asyncpg.Pool, user_id: int):
    return await pool.fetchrow(
        """
        SELECT u.user_id, u.username, u.first_name, u.created_at,
               COUNT(a.id)::int AS total_ads,
               COUNT(a.id) FILTER (WHERE a.status = 'approved')::int AS approved_ads,
               MIN(a.created_at) AS first_listing_at
        FROM users u LEFT JOIN ads a ON a.user_id = u.user_id
        WHERE u.user_id = $1
        GROUP BY u.user_id
        """,
        user_id,
    )


async def bump_ad(pool: asyncpg.Pool, user_id: int, ad_id: int) -> bool:
    row = await pool.fetchval(
        """
        UPDATE ads SET bumped_at = NOW()
        WHERE id = $1 AND user_id = $2 AND status = 'approved'
          AND (bumped_at IS NULL OR bumped_at <= NOW() - INTERVAL '24 hours')
        RETURNING id
        """,
        ad_id, user_id,
    )
    return bool(row)


async def set_ad_featured(pool: asyncpg.Pool, ad_id: int, hours: int = 24) -> bool:
    hours = max(1, min(int(hours), 168))
    row = await pool.fetchval(
        """
        UPDATE ads SET featured_until = NOW() + ($2 * INTERVAL '1 hour')
        WHERE id = $1 AND status = 'approved'
        RETURNING id
        """,
        ad_id, hours,
    )
    return bool(row)


async def get_advanced_analytics(pool: asyncpg.Pool) -> dict:
    row = await pool.fetchrow(
        """
        SELECT
          (SELECT COUNT(*) FROM users WHERE created_at >= NOW() - INTERVAL '7 days')::int AS new_users_7d,
          (SELECT COUNT(*) FROM activity_logs WHERE created_at >= NOW() - INTERVAL '7 days')::int AS events_7d,
          (SELECT COUNT(DISTINCT user_id) FROM activity_logs WHERE created_at >= NOW() - INTERVAL '7 days')::int AS active_users_7d,
          (SELECT COUNT(*) FROM ads WHERE created_at >= NOW() - INTERVAL '7 days')::int AS new_ads_7d,
          (SELECT COUNT(*) FROM ads WHERE status = 'approved' AND created_at >= NOW() - INTERVAL '7 days')::int AS approved_ads_7d,
          (SELECT COUNT(*) FROM ads WHERE status = 'rejected' AND created_at >= NOW() - INTERVAL '7 days')::int AS rejected_ads_7d,
          (SELECT COUNT(*) FROM favorites)::int AS saved_ads_total,
          (SELECT COUNT(*) FROM ads WHERE featured_until > NOW())::int AS featured_ads,
          (SELECT COUNT(*) FROM reports WHERE status = 'open')::int AS open_reports
        """
    )
    return dict(row)


async def get_user_language(pool: asyncpg.Pool, user_id: int) -> str:
    value = await pool.fetchval("SELECT language FROM users WHERE user_id = $1", user_id)
    return value if value in LANGUAGES else "fa"


async def set_user_language(pool: asyncpg.Pool, user_id: int, language: str) -> None:
    if language not in LANGUAGES:
        return
    await pool.execute("UPDATE users SET language = $2 WHERE user_id = $1", user_id, language)


async def is_staff(pool: asyncpg.Pool, user_id: int, owner_ids: set[int]) -> bool:
    if user_id in owner_ids:
        return True
    role = await pool.fetchval("SELECT role FROM roles WHERE user_id = $1", user_id)
    return role in {"admin", "moderator"}


async def can_manage_channels(pool: asyncpg.Pool, user_id: int, owner_ids: set[int]) -> bool:
    if user_id in owner_ids:
        return True
    role = await pool.fetchval("SELECT role FROM roles WHERE user_id = $1", user_id)
    return role in {"admin", "channel_manager"}


async def is_owner(pool: asyncpg.Pool, user_id: int, owner_ids: set[int]) -> bool:
    return user_id in owner_ids


async def get_staff_ids(pool: asyncpg.Pool, owner_ids: set[int]) -> set[int]:
    ids = set(owner_ids)
    rows = await pool.fetch(
        "SELECT user_id FROM roles WHERE role IN ('admin', 'moderator')"
    )
    ids.update(row["user_id"] for row in rows)
    return ids


async def create_ad(
    pool: asyncpg.Pool,
    user_id: int,
    body: str,
    media_items: list[dict],
    public_contact: str | None,
    category: str = "other",
) -> int:
    """Create a listing with per-user locking, anti-spam and duplicate protection."""
    allowed_categories = {"electronics", "vehicles", "property", "services", "gaming", "other"}
    category = category if category in allowed_categories else "other"
    first = media_items[0] if media_items else {}
    async with pool.acquire() as conn:
        async with conn.transaction():
            # Serialize listing submissions for this Telegram account to prevent races.
            await conn.execute("SELECT pg_advisory_xact_lock($1::bigint)", user_id)
            blocked = await conn.fetchval(
                "SELECT is_blocked FROM users WHERE user_id = $1", user_id
            )
            if blocked:
                raise PermissionError("account_blocked")
            verified = await conn.fetchval(
                "SELECT phone_verified_at IS NOT NULL FROM users WHERE user_id = $1",
                user_id,
            )
            if not verified:
                raise PermissionError("phone_not_verified")
            recent_count = await conn.fetchval(
                "SELECT COUNT(*) FROM ads WHERE user_id = $1 AND created_at >= NOW() - INTERVAL '1 hour'",
                user_id,
            )
            if recent_count >= 3:
                raise ValueError("listing_rate_limit")
            duplicate = await conn.fetchval(
                """
                SELECT EXISTS(
                    SELECT 1 FROM ads
                    WHERE user_id = $1 AND LOWER(body) = LOWER($2)
                      AND created_at >= NOW() - INTERVAL '24 hours'
                )
                """,
                user_id, body,
            )
            if duplicate:
                raise ValueError("duplicate_listing")
            return await conn.fetchval(
                """
                INSERT INTO ads(
                    user_id, body, media_type, media_file_id, media_items,
                    public_contact, category
                )
                VALUES($1, $2, $3, $4, $5::jsonb, $6, $7)
                RETURNING id
                """,
                user_id, body, first.get("type"), first.get("file_id"),
                json.dumps(media_items), public_contact, category,
            )


def decode_media_items(ad) -> list[dict]:
    try:
        raw = ad["media_items"]
    except (KeyError, TypeError):
        raw = None
    if raw:
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except json.JSONDecodeError:
                raw = []
        if isinstance(raw, list) and raw:
            return raw
    try:
        legacy_type = ad["media_type"]
        legacy_file_id = ad["media_file_id"]
    except (KeyError, TypeError):
        legacy_type = legacy_file_id = None
    if legacy_type and legacy_file_id:
        return [{"type": legacy_type, "file_id": legacy_file_id}]
    return []


async def get_ad(pool: asyncpg.Pool, ad_id: int):
    return await pool.fetchrow("SELECT * FROM ads WHERE id = $1", ad_id)


async def get_user_ads(pool: asyncpg.Pool, user_id: int, limit: int = 10):
    return await pool.fetch(
        """
        SELECT id, body, status, rejection_reason, created_at, expires_at
        FROM ads WHERE user_id = $1 ORDER BY created_at DESC LIMIT $2
        """,
        user_id, limit,
    )


async def get_dashboard_stats(pool: asyncpg.Pool) -> dict:
    row = await pool.fetchrow(
        """
        SELECT
            (SELECT COUNT(*) FROM ads)::int AS total,
            (SELECT COUNT(*) FROM ads WHERE status = 'pending')::int AS pending,
            (SELECT COUNT(*) FROM ads WHERE status = 'approved')::int AS approved,
            (SELECT COUNT(*) FROM ads WHERE status = 'rejected')::int AS rejected,
            (SELECT COUNT(*) FROM ads WHERE status = 'expired')::int AS expired,
            (SELECT COUNT(*) FROM users)::int AS users,
            (SELECT COUNT(*) FROM channels WHERE active = TRUE)::int AS channels,
            (SELECT COUNT(*) FROM reports WHERE status = 'open')::int AS reports,
            (SELECT COUNT(*) FROM support_tickets WHERE status = 'open')::int AS support
        """
    )
    return dict(row)


async def get_pending_ads(pool: asyncpg.Pool, limit: int = 20, offset: int = 0):
    return await pool.fetch(
        "SELECT * FROM ads WHERE status = 'pending' ORDER BY created_at ASC LIMIT $1 OFFSET $2",
        limit, offset,
    )


async def count_pending_ads(pool: asyncpg.Pool) -> int:
    return await pool.fetchval("SELECT COUNT(*) FROM ads WHERE status = 'pending'")


async def get_open_reports(pool: asyncpg.Pool, limit: int = 20):
    return await pool.fetch(
        """
        SELECT r.id, r.ad_id, r.reporter_id, r.reason, r.created_at, a.body
        FROM reports r JOIN ads a ON a.id = r.ad_id
        WHERE r.status = 'open' ORDER BY r.created_at ASC LIMIT $1
        """,
        limit,
    )


async def create_report(pool: asyncpg.Pool, ad_id: int, reporter_id: int, reason: str):
    return await pool.fetchval(
        """
        INSERT INTO reports(ad_id, reporter_id, reason)
        VALUES($1, $2, $3)
        ON CONFLICT(ad_id, reporter_id) DO NOTHING
        RETURNING id
        """,
        ad_id, reporter_id, reason[:500],
    )


async def close_report(pool: asyncpg.Pool, report_id: int, status: str = "reviewed"):
    if status not in {"reviewed", "dismissed"}:
        return False
    result = await pool.execute(
        "UPDATE reports SET status = $2 WHERE id = $1 AND status = 'open'",
        report_id, status,
    )
    return result.endswith("1")


async def set_ad_status(
    pool: asyncpg.Pool,
    ad_id: int,
    status: str,
    reviewer_id: int,
    rejection_reason: str | None = None,
) -> bool:
    result = await pool.execute(
        """
        UPDATE ads
        SET status = $2,
            reviewed_by = $3,
            rejection_reason = CASE WHEN $2 = 'rejected' THEN $4 ELSE NULL END
        WHERE id = $1 AND status = 'pending'
        """,
        ad_id, status, reviewer_id, rejection_reason,
    )
    return result.endswith("1")


async def add_channel(pool: asyncpg.Pool, channel_id: str, title: str | None) -> None:
    await pool.execute(
        """
        INSERT INTO channels(channel_id, title, active) VALUES($1, $2, TRUE)
        ON CONFLICT(channel_id) DO UPDATE SET title = EXCLUDED.title, active = TRUE
        """,
        channel_id, title,
    )


async def remove_channel(pool: asyncpg.Pool, channel_id: str) -> bool:
    result = await pool.execute(
        "UPDATE channels SET active = FALSE WHERE channel_id = $1 AND active = TRUE",
        channel_id,
    )
    return result.endswith("1")


async def get_channels(pool: asyncpg.Pool):
    return await pool.fetch(
        "SELECT channel_id, title FROM channels WHERE active = TRUE ORDER BY added_at"
    )


async def list_team(pool: asyncpg.Pool):
    return await pool.fetch(
        """
        SELECT r.user_id, u.username, r.role
        FROM roles r LEFT JOIN users u ON u.user_id = r.user_id
        ORDER BY r.role, r.user_id LIMIT 50
        """
    )


async def set_role(pool: asyncpg.Pool, user_id: int, role: str) -> None:
    if role == "user":
        await pool.execute("DELETE FROM roles WHERE user_id = $1", user_id)
        return
    await pool.execute(
        """
        INSERT INTO roles(user_id, role) VALUES($1, $2)
        ON CONFLICT(user_id) DO UPDATE SET role = EXCLUDED.role
        """,
        user_id, role,
    )


async def record_publication(pool: asyncpg.Pool, ad_id: int, channel_id: str, message_id: int) -> None:
    await pool.execute(
        """
        INSERT INTO ad_publications(ad_id, channel_id, message_id)
        VALUES($1, $2, $3)
        """,
        ad_id, channel_id, message_id,
    )


async def expire_due_ads(pool: asyncpg.Pool):
    async with pool.acquire() as conn:
        async with conn.transaction():
            rows = await conn.fetch(
                """
                WITH due AS (
                    UPDATE ads
                    SET status = 'expired'
                    WHERE status = 'approved' AND expires_at <= NOW()
                    RETURNING id
                )
                SELECT p.ad_id, p.channel_id, p.message_id
                FROM ad_publications p
                JOIN due ON due.id = p.ad_id
                """
            )
    return rows


async def search_approved_ads(pool: asyncpg.Pool, query: str, limit: int = 5):
    return await pool.fetch(
        """
        SELECT * FROM ads
        WHERE status = 'approved' AND body ILIKE $1
        ORDER BY created_at DESC LIMIT $2
        """,
        f"%{query[:80]}%", limit,
    )


async def create_contact_thread(
    pool: asyncpg.Pool,
    chat_id: int,
    inbox_message_id: int,
    ad_id: int,
    advertiser_id: int,
    interested_user_id: int,
) -> None:
    await pool.execute(
        """
        INSERT INTO contact_threads(chat_id, inbox_message_id, ad_id, advertiser_id, interested_user_id)
        VALUES($1, $2, $3, $4, $5)
        ON CONFLICT(chat_id, inbox_message_id) DO NOTHING
        """,
        chat_id, inbox_message_id, ad_id, advertiser_id, interested_user_id,
    )


async def get_contact_thread(pool: asyncpg.Pool, chat_id: int, inbox_message_id: int):
    return await pool.fetchrow(
        "SELECT * FROM contact_threads WHERE chat_id = $1 AND inbox_message_id = $2",
        chat_id, inbox_message_id,
    )


async def reopen_ad(pool: asyncpg.Pool, ad_id: int) -> None:
    await pool.execute(
        "UPDATE ads SET status = 'pending', reviewed_by = NULL WHERE id = $1 AND status = 'approved'",
        ad_id,
    )


async def create_support_ticket(pool: asyncpg.Pool, user_id: int, message: str) -> int:
    return await pool.fetchval(
        """
        INSERT INTO support_tickets(user_id, initial_message)
        VALUES($1, $2) RETURNING id
        """,
        user_id, message[:3000],
    )


async def get_support_ticket(pool: asyncpg.Pool, ticket_id: int):
    return await pool.fetchrow(
        "SELECT * FROM support_tickets WHERE id = $1",
        ticket_id,
    )


async def list_open_support_tickets(pool: asyncpg.Pool, limit: int = 20):
    return await pool.fetch(
        """
        SELECT t.id, t.user_id, t.initial_message, t.assigned_to,
               t.created_at, u.username
        FROM support_tickets t
        LEFT JOIN users u ON u.user_id = t.user_id
        WHERE t.status = 'open'
        ORDER BY t.updated_at DESC
        LIMIT $1
        """,
        limit,
    )


async def assign_support_ticket(pool: asyncpg.Pool, ticket_id: int, agent_id: int) -> bool:
    result = await pool.execute(
        """
        UPDATE support_tickets
        SET assigned_to = $2, updated_at = NOW()
        WHERE id = $1 AND status = 'open'
          AND (assigned_to IS NULL OR assigned_to = $2)
        """,
        ticket_id, agent_id,
    )
    return result.endswith("1")


async def close_support_ticket(pool: asyncpg.Pool, ticket_id: int):
    return await pool.fetchrow(
        """
        UPDATE support_tickets
        SET status = 'closed', updated_at = NOW()
        WHERE id = $1 AND status = 'open'
        RETURNING user_id, assigned_to
        """,
        ticket_id,
    )


async def save_support_reply_map(
    pool: asyncpg.Pool,
    chat_id: int,
    message_id: int,
    ticket_id: int,
    user_id: int,
    agent_id: int,
) -> None:
    await pool.execute(
        """
        INSERT INTO support_reply_map(chat_id, message_id, ticket_id, user_id, agent_id)
        VALUES($1, $2, $3, $4, $5)
        ON CONFLICT(chat_id, message_id) DO NOTHING
        """,
        chat_id, message_id, ticket_id, user_id, agent_id,
    )


async def get_support_reply_map(pool: asyncpg.Pool, chat_id: int, message_id: int):
    return await pool.fetchrow(
        """
        SELECT m.*, t.status AS ticket_status, t.assigned_to
        FROM support_reply_map m
        JOIN support_tickets t ON t.id = m.ticket_id
        WHERE m.chat_id = $1 AND m.message_id = $2
        """,
        chat_id, message_id,
    )



async def get_latest_approved_ads(pool: asyncpg.Pool, limit: int = 1, offset: int = 0):
    return await pool.fetch(
        """
        SELECT * FROM ads
        WHERE status = 'approved'
        ORDER BY CASE WHEN featured_until > NOW() THEN 0 ELSE 1 END,
                 COALESCE(bumped_at, created_at) DESC, created_at DESC
        LIMIT $1 OFFSET $2
        """,
        limit, offset,
    )


async def count_approved_ads(pool: asyncpg.Pool) -> int:
    return await pool.fetchval("SELECT COUNT(*) FROM ads WHERE status = 'approved'")
