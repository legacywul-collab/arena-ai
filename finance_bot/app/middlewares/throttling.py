from __future__ import annotations
import time
from typing import Any, Awaitable, Callable
from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject


class ThrottlingMiddleware(BaseMiddleware):
    """Limit each user to one interaction per second."""
    def __init__(self) -> None:
        self.last: dict[int, float] = {}

    async def __call__(self, handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]], event: TelegramObject, data: dict[str, Any]) -> Any:
        user = data.get('event_from_user')
        now = time.monotonic()
        if user:
            if now - self.last.get(user.id, 0) < 1:
                if isinstance(event, CallbackQuery):
                    await event.answer('⏳ Подождите секунду', show_alert=False)
                elif isinstance(event, Message):
                    await event.answer('⏳ Подождите секунду.')
                return None
            self.last[user.id] = now
            if len(self.last) > 10000:
                self.last = {key: value for key, value in self.last.items() if now - value < 60}
        return await handler(event, data)
