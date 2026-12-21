from __future__ import annotations
from typing import Any, Awaitable, Callable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from app.database.db import connect
from app.database.queries import ensure_user


class DatabaseMiddleware(BaseMiddleware):
    """Provide an isolated connection and user for each incoming update."""
    def __init__(self, path: str) -> None:
        self.path = path

    async def __call__(self, handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]], event: TelegramObject, data: dict[str, Any]) -> Any:
        db = await connect(self.path)
        try:
            data['db'] = db
            user = data.get('event_from_user')
            if user:
                data['user'] = await ensure_user(db, user.id, user.username)
            return await handler(event, data)
        finally:
            await db.close()
