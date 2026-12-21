from __future__ import annotations

from pathlib import Path
import aiosqlite
from app.database.models import SCHEMA


async def connect(path: str) -> aiosqlite.Connection:
    """Open a database connection with foreign keys enabled."""
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = await aiosqlite.connect(path, timeout=30)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys=ON")
    await db.execute("PRAGMA busy_timeout=30000")
    return db


async def init_db(path: str) -> None:
    """Create the schema if necessary."""
    db = await connect(path)
    try:
        await db.executescript(SCHEMA)
        await db.commit()
    finally:
        await db.close()
