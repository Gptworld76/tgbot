from pathlib import Path
import aiosqlite
from datetime import datetime, timezone

class Store:
    def __init__(self, data_dir: str):
        self.path = str(Path(data_dir) / "sherlok.sqlite3")

    async def init(self):
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.path) as db:
            await db.executescript('''
            CREATE TABLE IF NOT EXISTS muted_chats(
              chat_id INTEGER PRIMARY KEY, title TEXT DEFAULT '', created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS archive(
              id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER NOT NULL,
              message_id INTEGER, sender_id INTEGER, body TEXT, kind TEXT DEFAULT 'message',
              created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS notes(
              id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL,
              body TEXT NOT NULL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS contacts(
              chat_id INTEGER PRIMARY KEY, title TEXT DEFAULT '', alias TEXT DEFAULT '',
              updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS settings(
              key TEXT PRIMARY KEY, value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS stats(
              key TEXT PRIMARY KEY, value INTEGER NOT NULL DEFAULT 0
            );
            ''')
            await db.commit()

    async def _one(self, sql, args=()):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute(sql, args)
            return await cur.fetchone()

    async def is_muted(self, chat_id):
        return await self._one("SELECT 1 FROM muted_chats WHERE chat_id=?", (chat_id,)) is not None

    async def mute(self, chat_id, title=""):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("INSERT OR REPLACE INTO muted_chats VALUES(?,?,?)",
                (chat_id, title[:100], datetime.now(timezone.utc).isoformat()))
            await db.commit()

    async def unmute(self, chat_id):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("DELETE FROM muted_chats WHERE chat_id=?", (chat_id,))
            await db.commit()

    async def muted(self):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute("SELECT chat_id,title,created_at FROM muted_chats ORDER BY created_at DESC")
            return await cur.fetchall()

    async def save_message(self, chat_id, message_id, sender_id, body, kind="message"):
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "INSERT INTO archive(chat_id,message_id,sender_id,body,kind,created_at) VALUES(?,?,?,?,?,?)",
                (chat_id, message_id, sender_id, (body or "[медиа без текста]")[:4000],
                 kind, datetime.now(timezone.utc).isoformat()))
            await db.commit()
        await self.inc("archived")

    async def recent_archive(self, limit=20):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute("SELECT chat_id,body,kind,created_at FROM archive ORDER BY id DESC LIMIT ?", (limit,))
            return await cur.fetchall()

    async def add_note(self, owner_id, body):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("INSERT INTO notes(owner_id,body,created_at) VALUES(?,?,?)",
                (owner_id, body[:2000], datetime.now(timezone.utc).isoformat()))
            await db.commit()

    async def get_notes(self, owner_id, limit=15):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute("SELECT id,body,created_at FROM notes WHERE owner_id=? ORDER BY id DESC LIMIT ?",
                                   (owner_id, limit))
            return await cur.fetchall()

    async def set_setting(self, key, value):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, str(value)))
            await db.commit()

    async def get_setting(self, key, default=""):
        row = await self._one("SELECT value FROM settings WHERE key=?", (key,))
        return row[0] if row else default

    async def inc(self, key, amount=1):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("INSERT INTO stats(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=value+excluded.value",
                             (key, amount))
            await db.commit()

    async def search_archive(self, query, limit=10):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute(
                "SELECT chat_id,body,kind,created_at FROM archive WHERE body LIKE ? ORDER BY id DESC LIMIT ?",
                (f"%{query[:100]}%", limit))
            return await cur.fetchall()

    async def archive_count(self):
        row = await self._one("SELECT COUNT(*) FROM archive")
        return row[0] if row else 0

    async def stats(self):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute("SELECT key,value FROM stats")
            return dict(await cur.fetchall())
