import os
import aiosqlite
from app.config import settings

async def init_db():
    folder = os.path.dirname(settings.database_path) or "."
    os.makedirs(folder, exist_ok=True)
    async with aiosqlite.connect(settings.database_path) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone TEXT UNIQUE NOT NULL,
                session_enc TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        await db.commit()

async def list_accounts():
    async with aiosqlite.connect(settings.database_path) as db:
        cur = await db.execute("SELECT id, phone, created_at FROM accounts ORDER BY id")
        return await cur.fetchall()

async def count_accounts():
    async with aiosqlite.connect(settings.database_path) as db:
        cur = await db.execute("SELECT COUNT(*) FROM accounts")
        return (await cur.fetchone())[0]

async def save_account(phone: str, encrypted_session: str):
    async with aiosqlite.connect(settings.database_path) as db:
        await db.execute(
            "INSERT OR REPLACE INTO accounts(phone, session_enc) VALUES(?, ?)",
            (phone, encrypted_session),
        )
        await db.commit()

async def get_account(account_id: int):
    async with aiosqlite.connect(settings.database_path) as db:
        cur = await db.execute(
            "SELECT id, phone, session_enc FROM accounts WHERE id=?", (account_id,)
        )
        return await cur.fetchone()

async def delete_account(account_id: int):
    async with aiosqlite.connect(settings.database_path) as db:
        await db.execute("DELETE FROM accounts WHERE id=?", (account_id,))
        await db.commit()

async def set_value(key: str, value: str):
    async with aiosqlite.connect(settings.database_path) as db:
        await db.execute(
            "INSERT OR REPLACE INTO settings(key, value) VALUES(?, ?)", (key, value)
        )
        await db.commit()

async def get_value(key: str):
    async with aiosqlite.connect(settings.database_path) as db:
        cur = await db.execute("SELECT value FROM settings WHERE key=?", (key,))
        row = await cur.fetchone()
        return row[0] if row else None
