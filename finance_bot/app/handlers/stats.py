from __future__ import annotations
import asyncio
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import aiosqlite
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message
from app.database.queries import transactions
from app.keyboards.inline import menu, periods
from app.services.analytics import bounds, summarize
from app.services.charts import chart
from app.services.excel_export import make_excel
from app.states.fsm import Period
from app.utils.formatters import money
from app.utils.validators import date

router = Router()


async def display_periods(message: Message, action: str) -> None:
    await message.answer('📅 Выберите период:', reply_markup=periods(action))


@router.message(Command('stats'))
async def stats_command(message: Message) -> None:
    await display_periods(message, 'stats')


@router.callback_query(F.data == 'page:stats')
async def stats_page(callback: CallbackQuery) -> None:
    await callback.answer()
    await display_periods(callback.message, 'stats')


@router.callback_query(F.data.regexp(r'^(stats|graph|export):(today|week|month|custom)$'))
async def period_callback(callback: CallbackQuery, state: FSMContext, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    action, period = callback.data.split(':')
    await callback.answer()
    if period == 'custom':
        await state.clear()
        await state.update_data(action=action)
        await state.set_state(Period.start)
        await callback.message.answer('📆 Введите дату начала в формате ДД.ММ.ГГГГ:')
        return
    today = datetime.now(ZoneInfo(user['timezone'])).date()
    start = today if period == 'today' else today - timedelta(days=today.weekday()) if period == 'week' else today.replace(day=1)
    await show_result(callback.message, db, user, action, start.isoformat(), today.isoformat())


@router.message(Period.start)
async def period_start(message: Message, state: FSMContext) -> None:
    try:
        value = date(message.text or '')
    except ValueError:
        await message.answer('⚠️ Введите корректную дату ДД.ММ.ГГГГ.'); return
    await state.update_data(start=value)
    await state.set_state(Period.end)
    await message.answer('📆 Введите дату окончания ДД.ММ.ГГГГ:')


@router.message(Period.end)
async def period_end(message: Message, state: FSMContext, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    try:
        value = date(message.text or '')
    except ValueError:
        await message.answer('⚠️ Введите корректную дату ДД.ММ.ГГГГ.'); return
    data = await state.get_data()
    if value < data['start']:
        await message.answer('⚠️ Окончание раньше начала. Попробуйте ещё раз.'); return
    await state.clear()
    await show_result(message, db, user, data['action'], data['start'], value)


async def show_result(message: Message, db: aiosqlite.Connection, user: aiosqlite.Row, action: str, start: str, end: str) -> None:
    if action == 'graph':
        await message.answer('📈 Выберите график:', reply_markup=menu([('🥧 Расходы по категориям', f'chart:pie:{start}:{end}'), ('📊 Динамика по дням', f'chart:bar:{start}:{end}'), ('📉 Накопительный баланс', f'chart:line:{start}:{end}')], 'page:graph'))
        return
    from datetime import date as date_type
    interval = bounds(date_type.fromisoformat(start), date_type.fromisoformat(end), user['timezone'])
    rows = await transactions(db, user['id'], *interval)
    if action == 'export':
        output = await asyncio.to_thread(make_excel, rows, user['timezone'])
        await message.answer_document(BufferedInputFile(output.getvalue(), filename=f'finance_{start}_{end}.xlsx'), caption='📥 Экспорт готов.')
    else:
        stats = await asyncio.to_thread(summarize, rows)
        currency = user['currency']
        top = '\n'.join(f'• {name}: {money(value, currency)}' for name, value in stats['top'].items()) or 'Нет расходов'
        await message.answer(f"📊 Статистика: {start} — {end}\n━━━\n➕ Доход: {money(stats['income'], currency)}\n➖ Расход: {money(stats['expense'], currency)}\n💰 Баланс: {money(stats['balance'], currency)}\n🧾 Средний чек расходов: {money(stats['average'], currency)}\n🔢 Операций: {stats['count']}\n🏆 Топ расходов:\n{top}")


@router.callback_query(F.data.startswith('chart:'))
async def chart_callback(callback: CallbackQuery, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    from datetime import date as date_type
    _, kind, start, end = callback.data.split(':')
    if kind not in ('pie', 'bar', 'line'):
        await callback.answer('Неизвестный график'); return
    await callback.answer('⏳ Готовим график')
    interval = bounds(date_type.fromisoformat(start), date_type.fromisoformat(end), user['timezone'])
    rows = await transactions(db, user['id'], *interval)
    image = await asyncio.to_thread(chart, rows, kind, user['timezone'])
    await callback.message.answer_photo(BufferedInputFile(image.getvalue(), filename='chart.png'))
