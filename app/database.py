import asyncpg


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id BIGINT PRIMARY KEY,
    username TEXT,
    language TEXT NOT NULL DEFAULT 'fa',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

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

CREATE INDEX IF NOT EXISTS ads_status_created_idx ON ads(status, created_at DESC);
CREATE INDEX IF NOT EXISTS ads_expiry_idx ON ads(expires_at) WHERE status = 'approved';
"""


async def create_pool(database_url: str) -> asyncpg.Pool:
    pool = await asyncpg.create_pool(database_url, min_size=1, max_size=10)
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


async def is_staff(pool: asyncpg.Pool, user_id: int, owner_ids: set[int]) -> bool:
    if user_id in owner_ids:
        return True
    role = await pool.fetchval("SELECT role FROM roles WHERE user_id = $1", user_id)
    return role in {"admin", "moderator"}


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
    media_type: str | None,
    media_file_id: str | None,
    public_contact: str | None,
) -> int:
    return await pool.fetchval(
        """
        INSERT INTO ads(user_id, body, media_type, media_file_id, public_contact)
        VALUES($1, $2, $3, $4, $5) RETURNING id
        """,
        user_id,
        body,
        media_type,
        media_file_id,
        public_contact,
    )


async def get_ad(pool: asyncpg.Pool, ad_id: int):
    return await pool.fetchrow("SELECT * FROM ads WHERE id = $1", ad_id)


async def list_pending(pool: asyncpg.Pool, limit: int = 25):
    return await pool.fetch(
        "SELECT * FROM ads WHERE status = 'pending' ORDER BY created_at LIMIT $1",
        limit,
    )


async def set_ad_status(
    pool: asyncpg.Pool, ad_id: int, status: str, reviewer_id: int
) -> bool:
    result = await pool.execute(
        """
        UPDATE ads SET status = $2, reviewed_by = $3
        WHERE id = $1 AND status = 'pending'
        """,
        ad_id,
        status,
        reviewer_id,
    )
    return result.endswith("1")


async def add_channel(pool: asyncpg.Pool, channel_id: str, title: str | None) -> None:
    await pool.execute(
        """
        INSERT INTO channels(channel_id, title, active) VALUES($1, $2, TRUE)
        ON CONFLICT(channel_id) DO UPDATE SET title = EXCLUDED.title, active = TRUE
        """,
        channel_id,
        title,
    )


async def get_channels(pool: asyncpg.Pool):
    return await pool.fetch(
        "SELECT channel_id FROM channels WHERE active = TRUE ORDER BY added_at"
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
        user_id,
        role,
    )
