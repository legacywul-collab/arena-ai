from unittest.mock import AsyncMock
import pytest
from aiogram import Bot, Dispatcher
from aiogram.types import Update
from app.database.db import connect, init_db
from app.database.queries import one
from app.handlers.start import router
from app.middlewares.db import DatabaseMiddleware


@pytest.mark.asyncio
async def test_start_creates_user(tmp_path):
    path = str(tmp_path / 'bot.db')
    await init_db(path)
    bot = Bot('123456:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghij')
    bot.session.make_request = AsyncMock(return_value=True)
    dispatcher = Dispatcher()
    dispatcher.update.outer_middleware(DatabaseMiddleware(path))
    dispatcher.include_router(router)
    update = Update.model_validate({'update_id': 1, 'message': {'message_id': 1, 'date': 1, 'chat': {'id': 123, 'type': 'private'}, 'from': {'id': 123, 'is_bot': False, 'first_name': 'Test'}, 'text': '/start', 'entities': [{'type': 'bot_command', 'offset': 0, 'length': 6}]}})
    try:
        await dispatcher.feed_update(bot, update)
        db = await connect(path)
        try:
            assert await one(db, 'SELECT id FROM users WHERE tg_id=?', (123,))
            assert bot.session.make_request.await_count == 1
        finally:
            await db.close()
    finally:
        await bot.session.close()
        dispatcher.sub_routers.remove(router)
        router._parent_router = None
