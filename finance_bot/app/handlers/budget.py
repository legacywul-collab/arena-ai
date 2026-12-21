from __future__ import annotations
from datetime import datetime
from zoneinfo import ZoneInfo
import aiosqlite
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from app.database import queries
from app.keyboards.inline import menu
from app.states.fsm import Budget
from app.utils.validators import amount
from app.utils.formatters import money
router = Router()

async def show(message: Message, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    month = datetime.now(ZoneInfo(user['timezone'])).strftime('%Y-%m')
    rows = await queries.all_rows(db, 'SELECT b.*,c.name FROM budgets b LEFT JOIN categories c ON c.id=b.category_id WHERE b.user_id=? AND b.month=?', (user['id'], month))
    lines = [f"• {r['name'] or 'Все расходы'}: {money(r['monthly_limit'], user['currency'])}" for r in rows]
    cats = await queries.categories(db, user['id'], 'expense')
    buttons = [('💳 Все расходы', 'budget:set:0')] + [(f"{r['icon']} {r['name']}", f"budget:set:{r['id']}") for r in cats]
    await message.answer(f"💳 Бюджет на {month}\n━━━\n" + ('\n'.join(lines) if lines else 'Лимиты не заданы.') + '\nВыберите лимит:', reply_markup=menu(buttons))

@router.message(Command('budget'))
async def command(message: Message, db: aiosqlite.Connection, user: aiosqlite.Row) -> None: await show(message, db, user)

@router.callback_query(F.data == 'page:budget')
async def page(callback: CallbackQuery, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    await callback.answer(); await show(callback.message, db, user)

@router.callback_query(F.data.startswith('budget:set:'))
async def set_budget(callback: CallbackQuery, state: FSMContext, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    category_id = int(callback.data.split(':')[2])
    if category_id and not await queries.one(db, 'SELECT id FROM categories WHERE id=? AND user_id=? AND type=?', (category_id, user['id'], 'expense')):
        await callback.answer('Категория недоступна'); return
    await state.clear(); await state.update_data(category_id=category_id or None); await state.set_state(Budget.amount)
    await callback.answer(); await callback.message.answer('💵 Введите месячный лимит:')

@router.message(Budget.amount)
async def save(message: Message, state: FSMContext, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    try: value = amount(message.text or '')
    except ValueError as exc:
        await message.answer(f'⚠️ {exc}'); return
    data = await state.get_data()
    month = datetime.now(ZoneInfo(user['timezone'])).strftime('%Y-%m')
    await db.execute('DELETE FROM budgets WHERE user_id=? AND category_id IS ? AND month=?', (user['id'], data['category_id'], month))
    await db.execute('INSERT INTO budgets(user_id,category_id,monthly_limit,month) VALUES(?,?,?,?)', (user['id'], data['category_id'], value, month))
    await db.commit(); await state.clear(); await message.answer('✅ Лимит установлен на текущий месяц.')
