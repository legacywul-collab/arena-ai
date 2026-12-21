from __future__ import annotations

import aiosqlite

DEFAULTS = {
    "income": [("Зарплата", "💼"), ("Фриланс", "💻"), ("Подарок", "🎁"), ("Инвестиции", "📈"), ("Прочее", "📦")],
    "expense": [("Еда", "🍔"), ("Транспорт", "🚕"), ("Жильё", "🏠"), ("Развлечения", "🎬"), ("Здоровье", "💊"), ("Одежда", "👕"), ("Образование", "📚"), ("Связь", "📱"), ("Прочее", "📦")],
}


async def one(db: aiosqlite.Connection, sql: str, args: tuple = ()) -> aiosqlite.Row | None:
    """Return one row."""
    async with db.execute(sql, args) as cursor:
        return await cursor.fetchone()


async def all_rows(db: aiosqlite.Connection, sql: str, args: tuple = ()) -> list[aiosqlite.Row]:
    """Return all rows."""
    async with db.execute(sql, args) as cursor:
        return await cursor.fetchall()


async def ensure_user(db: aiosqlite.Connection, tg_id: int, username: str | None) -> aiosqlite.Row:
    """Create a user and their default categories atomically."""
    await db.execute("INSERT INTO users(tg_id,username) VALUES(?,?) ON CONFLICT(tg_id) DO UPDATE SET username=excluded.username", (tg_id, username))
    user = await one(db, "SELECT * FROM users WHERE tg_id=?", (tg_id,))
    assert user is not None
    for kind, categories in DEFAULTS.items():
        await db.executemany("INSERT OR IGNORE INTO categories(user_id,name,type,icon,is_default) VALUES(?,?,?,?,1)", [(user["id"], name, kind, icon) for name, icon in categories])
    await db.commit()
    return user


async def categories(db: aiosqlite.Connection, user_id: int, kind: str | None = None) -> list[aiosqlite.Row]:
    """List user categories, optionally by type."""
    return await all_rows(db, "SELECT * FROM categories WHERE user_id=? AND (? IS NULL OR type=?) ORDER BY id", (user_id, kind, kind))


async def transactions(db: aiosqlite.Connection, user_id: int, start: str, end: str) -> list[dict]:
    """Fetch transactions in a half-open UTC interval."""
    rows = await all_rows(db, "SELECT t.*, c.name AS category, c.icon FROM transactions t JOIN categories c ON c.id=t.category_id WHERE t.user_id=? AND t.created_at>=? AND t.created_at<? ORDER BY t.created_at", (user_id, start, end))
    return [dict(row) for row in rows]
