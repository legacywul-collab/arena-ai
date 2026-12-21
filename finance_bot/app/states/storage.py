from __future__ import annotations
from datetime import timedelta
from time import monotonic
from typing import Any
from aiogram.fsm.state import State
from aiogram.fsm.storage.base import StorageKey
from aiogram.fsm.storage.memory import MemoryStorage


class ExpiringMemoryStorage(MemoryStorage):
    """Expire inactive conversations and their data after a configurable TTL."""
    def __init__(self, ttl: timedelta = timedelta(minutes=30)) -> None:
        super().__init__()
        self.ttl = ttl.total_seconds()
        self.touched: dict[StorageKey, float] = {}

    async def _expire(self, key: StorageKey) -> None:
        touched = self.touched.get(key)
        if touched is not None and monotonic() - touched >= self.ttl:
            await super().set_state(key, None)
            await super().set_data(key, {})
            self.touched.pop(key, None)

    async def set_state(self, key: StorageKey, state: str | State | None = None) -> None:
        await super().set_state(key, state)
        if state is None:
            self.touched.pop(key, None)
        else:
            self.touched[key] = monotonic()

    async def get_state(self, key: StorageKey) -> str | None:
        await self._expire(key)
        return await super().get_state(key)

    async def set_data(self, key: StorageKey, data: dict[str, Any]) -> None:
        await self._expire(key)
        await super().set_data(key, data)
        if data:
            self.touched[key] = monotonic()

    async def get_data(self, key: StorageKey) -> dict[str, Any]:
        await self._expire(key)
        return await super().get_data(key)
