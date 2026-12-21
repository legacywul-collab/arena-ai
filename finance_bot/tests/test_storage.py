from datetime import timedelta
import pytest
from aiogram.fsm.storage.base import StorageKey
from app.states.storage import ExpiringMemoryStorage

@pytest.mark.asyncio
async def test_expired_state_and_data():
    storage = ExpiringMemoryStorage(timedelta(seconds=0))
    key = StorageKey(bot_id=1, chat_id=2, user_id=2)
    await storage.set_state(key, 'test:state')
    assert await storage.get_state(key) is None
    assert await storage.get_data(key) == {}
