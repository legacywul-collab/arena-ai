from __future__ import annotations
import asyncio
import sys
from aiogram import Bot, Dispatcher
from aiogram.types import ErrorEvent
from loguru import logger
from config import Settings
from app.database.db import init_db
from app.handlers import start, transactions, stats, graphs, goals, budget, export, categories, settings
from app.middlewares.db import DatabaseMiddleware
from app.middlewares.throttling import ThrottlingMiddleware
from app.services.scheduler import make_scheduler
from app.states.storage import ExpiringMemoryStorage


async def main() -> None:
    """Initialize services and run polling until shutdown."""
    config = Settings.load()
    logger.remove()
    logger.add(sys.stdout, level='INFO')
    logger.add('finance_bot.log', rotation='10 MB', retention='10 days', enqueue=True)
    await init_db(config.database_path)
    bot = Bot(config.bot_token)
    dispatcher = Dispatcher(storage=ExpiringMemoryStorage())
    dispatcher.update.outer_middleware(ThrottlingMiddleware())
    dispatcher.update.outer_middleware(DatabaseMiddleware(config.database_path))
    for router in (start.router, transactions.router, stats.router, graphs.router, goals.router, budget.router, export.router, categories.router, settings.router):
        dispatcher.include_router(router)

    @dispatcher.errors()
    async def on_error(event: ErrorEvent) -> bool:
        logger.opt(exception=event.exception).error('Ошибка обработки обновления')
        message = event.update.message or (event.update.callback_query.message if event.update.callback_query else None)
        if event.update.callback_query:
            try: await event.update.callback_query.answer('⚠️ Произошла ошибка.')
            except Exception: logger.exception('Не удалось ответить на callback')
        if message:
            try: await message.answer('⚠️ Не удалось выполнить действие. Попробуйте ещё раз или /cancel.')
            except Exception: logger.exception('Не удалось отправить сообщение об ошибке')
        return True

    scheduler = make_scheduler(bot, config.database_path)
    scheduler.start()
    try:
        await dispatcher.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
        await bot.session.close()


if __name__ == '__main__':
    asyncio.run(main())
