from __future__ import annotations
from datetime import datetime
from zoneinfo import ZoneInfo
from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from loguru import logger
from app.database.db import connect
from app.database.queries import all_rows, one
from app.services.analytics import bounds
from app.utils.formatters import money


async def check_notifications(bot: Bot, path: str) -> None:
    """Check budget thresholds and daily local-time summaries."""
    db = await connect(path)
    try:
        users = await all_rows(db, 'SELECT * FROM users')
        for user in users:
            try:
                now = datetime.now(ZoneInfo(user['timezone']))
                month = now.strftime('%Y-%m')
                start, end = bounds(now.date().replace(day=1), now.date(), user['timezone'])
                budgets = await all_rows(db, 'SELECT b.*,c.name FROM budgets b LEFT JOIN categories c ON c.id=b.category_id WHERE b.user_id=? AND b.month=?', (user['id'], month))
                total_budget = None
                total_spent = 0.0
                for budget in budgets:
                    row = await one(db, "SELECT COALESCE(SUM(amount),0) AS total FROM transactions WHERE user_id=? AND type='expense' AND created_at>=? AND created_at<? AND (? IS NULL OR category_id=?)", (user['id'], start, end, budget['category_id'], budget['category_id']))
                    spent = row['total']
                    if budget['category_id'] is None:
                        total_budget, total_spent = budget['monthly_limit'], spent
                    level = 100 if spent > budget['monthly_limit'] else 80 if spent > budget['monthly_limit'] * .8 else 0
                    if level and not budget[f'notified_{level}']:
                        label = budget['name'] or 'все расходы'
                        await bot.send_message(user['tg_id'], f"{'🚨' if level == 100 else '⚠️'} Бюджет «{label}»: потрачено {money(spent, user['currency'])} из {money(budget['monthly_limit'], user['currency'])} (более {level}%).")
                        if level == 100:
                            await db.execute('UPDATE budgets SET notified_100=1, notified_80=1 WHERE id=?', (budget['id'],))
                        else:
                            await db.execute('UPDATE budgets SET notified_80=1 WHERE id=?', (budget['id'],))
                        await db.commit()
                # A durable local-date key makes retries and scheduler restarts idempotent.
                log_type = 'daily:' + now.date().isoformat()
                if now.strftime('%H:%M') >= user['notify_time'] and not await one(db, 'SELECT id FROM notifications_log WHERE user_id=? AND type=?', (user['id'], log_type)):
                    day_start, day_end = bounds(now.date(), now.date(), user['timezone'])
                    row = await one(db, "SELECT COALESCE(SUM(amount),0) AS total FROM transactions WHERE user_id=? AND type='expense' AND created_at>=? AND created_at<?", (user['id'], day_start, day_end))
                    remaining = money(total_budget - total_spent, user['currency']) if total_budget is not None else 'общий лимит не задан'
                    await bot.send_message(user['tg_id'], f"🌙 Сегодня потрачено {money(row['total'], user['currency'])}, осталось до лимита: {remaining}.")
                    await db.execute('INSERT INTO notifications_log(user_id,type) VALUES(?,?)', (user['id'], log_type))
                    await db.commit()
            except Exception:
                await db.rollback()
                logger.exception('Ошибка уведомления пользователя {}', user['tg_id'])
    finally:
        await db.close()


def make_scheduler(bot: Bot, path: str) -> AsyncIOScheduler:
    """Create a non-overlapping minute scheduler."""
    scheduler = AsyncIOScheduler(timezone='UTC')
    scheduler.add_job(check_notifications, 'interval', minutes=1, args=[bot, path], max_instances=1, coalesce=True)
    return scheduler
