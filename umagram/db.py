"""SQLite storage."""

from datetime import date

import aiosqlite

from . import config as c

SCHEMA = """
CREATE TABLE IF NOT EXISTS horses (
    chat_id    INTEGER NOT NULL,
    user_id    INTEGER NOT NULL,
    username   TEXT,
    owner_name TEXT NOT NULL,
    name       TEXT NOT NULL,
    photo_id   TEXT,
    fans       INTEGER NOT NULL,
    mood       INTEGER NOT NULL,
    last_care  TEXT,
    created    TEXT NOT NULL,
    friendly_date  TEXT,
    friendly_count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (chat_id, user_id)
);
CREATE TABLE IF NOT EXISTS chats (
    chat_id INTEGER PRIMARY KEY,
    active  INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS prompts (
    chat_id    INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    user_id    INTEGER NOT NULL,
    action     TEXT NOT NULL,
    PRIMARY KEY (chat_id, message_id)
);
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


class Database:
    def __init__(self, conn: aiosqlite.Connection):
        self.conn = conn

    @classmethod
    async def open(cls, path: str) -> "Database":
        conn = await aiosqlite.connect(path)
        conn.row_factory = aiosqlite.Row
        await conn.executescript(SCHEMA)
        async with conn.execute("PRAGMA table_info(horses)") as cur:
            columns = {row["name"] for row in await cur.fetchall()}
        if "friendly_date" not in columns:  # databases created before friendly matches
            await conn.execute("ALTER TABLE horses ADD COLUMN friendly_date TEXT")
            await conn.execute(
                "ALTER TABLE horses ADD COLUMN friendly_count INTEGER NOT NULL DEFAULT 0"
            )
        await conn.commit()
        return cls(conn)

    async def close(self) -> None:
        await self.conn.close()

    async def _all(self, sql: str, *args) -> list[dict]:
        async with self.conn.execute(sql, args) as cur:
            return [dict(r) for r in await cur.fetchall()]

    async def _one(self, sql: str, *args) -> dict | None:
        rows = await self._all(sql, *args)
        return rows[0] if rows else None

    async def _run(self, sql: str, *args) -> None:
        await self.conn.execute(sql, args)
        await self.conn.commit()

    # --- horses ---

    async def horse(self, chat_id: int, user_id: int) -> dict | None:
        return await self._one(
            "SELECT * FROM horses WHERE chat_id=? AND user_id=?", chat_id, user_id
        )

    async def horse_by_username(self, chat_id: int, username: str) -> dict | None:
        return await self._one(
            "SELECT * FROM horses WHERE chat_id=? AND username=? COLLATE NOCASE",
            chat_id,
            username,
        )

    async def horses(self, chat_id: int) -> list[dict]:
        return await self._all("SELECT * FROM horses WHERE chat_id=?", chat_id)

    async def create_horse(
        self, chat_id: int, user_id: int, username: str | None, owner_name: str,
        name: str, today: date,
    ) -> None:
        await self.conn.execute(
            "INSERT INTO horses (chat_id, user_id, username, owner_name, name, fans, mood, created)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (chat_id, user_id, username, owner_name, name, c.START_FANS, c.START_MOOD,
             today.isoformat()),
        )
        await self.conn.execute(
            "INSERT INTO chats (chat_id, active) VALUES (?, 1)"
            " ON CONFLICT(chat_id) DO UPDATE SET active=1",
            (chat_id,),
        )
        await self.conn.commit()

    async def touch_owner(
        self, chat_id: int, user_id: int, username: str | None, owner_name: str
    ) -> None:
        await self._run(
            "UPDATE horses SET username=?, owner_name=? WHERE chat_id=? AND user_id=?",
            username, owner_name, chat_id, user_id,
        )

    async def set_name(self, chat_id: int, user_id: int, name: str) -> None:
        await self._run(
            "UPDATE horses SET name=? WHERE chat_id=? AND user_id=?", name, chat_id, user_id
        )

    async def set_photo(self, chat_id: int, user_id: int, photo_id: str) -> None:
        await self._run(
            "UPDATE horses SET photo_id=? WHERE chat_id=? AND user_id=?",
            photo_id, chat_id, user_id,
        )

    async def apply_care(self, chat_id: int, user_id: int, mood: int, today: date) -> bool:
        """Returns False if the horse was already cared for today."""
        cur = await self.conn.execute(
            "UPDATE horses SET mood=?, last_care=? WHERE chat_id=? AND user_id=?"
            " AND (last_care IS NULL OR last_care<>?)",
            (mood, today.isoformat(), chat_id, user_id, today.isoformat()),
        )
        await self.conn.commit()
        return cur.rowcount > 0

    async def apply_results(self, chat_id: int, rows: list[tuple[int, int, int]]) -> None:
        """rows: (user_id, fans_gain, new_mood)."""
        await self.conn.executemany(
            "UPDATE horses SET fans=fans+?, mood=? WHERE chat_id=? AND user_id=?",
            [(fans, mood, chat_id, uid) for uid, fans, mood in rows],
        )
        await self.conn.commit()

    async def set_stats(self, chat_id: int, rows: list[tuple[int, int, int]]) -> None:
        """rows: (user_id, fans, mood)."""
        await self.conn.executemany(
            "UPDATE horses SET fans=?, mood=? WHERE chat_id=? AND user_id=?",
            [(fans, mood, chat_id, uid) for uid, fans, mood in rows],
        )
        await self.conn.commit()

    async def use_friendly(self, chat_id: int, user_id: int, today: date, limit: int) -> bool:
        """Count one friendly match against the challenger's daily allowance; False if today's limit is used up."""
        day = today.isoformat()
        cur = await self.conn.execute(
            "UPDATE horses SET"
            " friendly_count = CASE WHEN friendly_date IS ? THEN friendly_count + 1 ELSE 1 END,"
            " friendly_date = ?"
            " WHERE chat_id=? AND user_id=? AND (friendly_date IS NOT ? OR friendly_count < ?)",
            (day, day, chat_id, user_id, day, limit),
        )
        await self.conn.commit()
        return cur.rowcount > 0

    async def set_moods(self, chat_id: int, rows: list[tuple[int, int]]) -> None:
        """rows: (user_id, mood)."""
        await self.conn.executemany(
            "UPDATE horses SET mood=? WHERE chat_id=? AND user_id=?",
            [(mood, chat_id, uid) for uid, mood in rows],
        )
        await self.conn.commit()

    async def drift_mood(self, amount: int) -> None:
        await self._run("UPDATE horses SET mood=MAX(?, mood-?)", c.MOOD_MIN, amount)

    # --- chats ---

    async def active_chats(self) -> list[int]:
        return [r["chat_id"] for r in await self._all("SELECT chat_id FROM chats WHERE active=1")]

    async def set_chat_active(self, chat_id: int, active: bool) -> None:
        await self._run("UPDATE chats SET active=? WHERE chat_id=?", int(active), chat_id)

    async def migrate_chat(self, old_id: int, new_id: int) -> None:
        for table in ("horses", "chats", "prompts"):
            await self.conn.execute(
                f"UPDATE OR IGNORE {table} SET chat_id=? WHERE chat_id=?", (new_id, old_id)
            )
        await self.conn.commit()

    # --- prompts (messages the owner must reply to) ---

    async def add_prompt(self, chat_id: int, message_id: int, user_id: int, action: str) -> None:
        await self._run(
            "INSERT OR REPLACE INTO prompts VALUES (?,?,?,?)", chat_id, message_id, user_id, action
        )

    async def prompt(self, chat_id: int, message_id: int) -> dict | None:
        return await self._one(
            "SELECT * FROM prompts WHERE chat_id=? AND message_id=?", chat_id, message_id
        )

    async def drop_prompt(self, chat_id: int, message_id: int) -> None:
        await self._run(
            "DELETE FROM prompts WHERE chat_id=? AND message_id=?", chat_id, message_id
        )

    async def claim_prompt(self, chat_id: int, message_id: int, action: str) -> bool:
        """Remove a prompt; True only for the caller that actually removed it."""
        cur = await self.conn.execute(
            "DELETE FROM prompts WHERE chat_id=? AND message_id=? AND action=?",
            (chat_id, message_id, action),
        )
        await self.conn.commit()
        return cur.rowcount > 0

    # --- meta ---

    async def meta(self, key: str) -> str | None:
        row = await self._one("SELECT value FROM meta WHERE key=?", key)
        return row["value"] if row else None

    async def set_meta(self, key: str, value: str) -> None:
        await self._run("INSERT OR REPLACE INTO meta VALUES (?,?)", key, value)
