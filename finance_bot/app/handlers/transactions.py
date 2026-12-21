from __future__ import annotations
from datetime import datetime
import asyncio
from zoneinfo import ZoneInfo
import aiosqlite
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from app.database import queries
from app.keyboards.inline import home, menu
from app.services.analytics import bounds, summarize
from app.services.classifier import classify
from app.states.fsm import Transaction
from app.utils.formatters import money
from app.utils.validators import amount

router = Router()


@router.callback_query(F.data.startswith('add:'))
async def begin(callback: CallbackQuery, state: FSMContext) -> None:
    kind = callback.data.split(':')[1]
    if kind not in ('income', 'expense'):
        await callback.answer('Неверный тип'); return
    await state.clear()
    await state.update_data(kind=kind)
    await state.set_state(Transaction.amount)
    await callback.answer()
    await callback.message.answer('💵 Введите сумму (например, 1250,50):')


@router.message(Transaction.amount)
async def get_amount(message: Message, state: FSMContext) -> None:
    try:
        value = amount(message.text or '')
    except ValueError as exc:
        await message.answer(f'⚠️ {exc}'); return
    await state.update_data(amount=value)
    await state.set_state(Transaction.description)
    await message.answer('📝 Введите описание или нажмите «Пропустить».', reply_markup=menu([('⏭ Пропустить', 'tx:skip')]))


async def choose(message: Message, state: FSMContext, db: aiosqlite.Connection, user: aiosqlite.Row, description: str) -> None:
    data = await state.get_data()
    await state.update_data(description=description)
    await state.set_state(Transaction.category)
    rows = await queries.categories(db, user['id'], data['kind'])
    suggested = classify(description, data['kind'])
    buttons = [(f"{row['icon']} {row['name']}" + (' ✅' if row['name'] == suggested else ''), f"txcat:{row['id']}") for row in rows]
    await message.answer('🏷 Выберите категорию' + (f' (предлагаем: {suggested})' if suggested else '') + ':', reply_markup=menu(buttons))


@router.callback_query(Transaction.description, F.data == 'tx:skip')
async def skip(callback: CallbackQuery, state: FSMContext, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    await callback.answer()
    await choose(callback.message, state, db, user, '')


@router.message(Transaction.description)
async def description(message: Message, state: FSMContext, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    await choose(message, state, db, user, (message.text or '')[:500])


@router.callback_query(Transaction.category, F.data.startswith('txcat:'))
async def save(callback: CallbackQuery, state: FSMContext, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    data = await state.get_data()
    category = await queries.one(db, 'SELECT * FROM categories WHERE id=? AND user_id=? AND type=?', (int(callback.data.split(':')[1]), user['id'], data['kind']))
    if not category:
        await callback.answer('Категория недоступна', show_alert=True); return
    await db.execute('INSERT INTO transactions(user_id,category_id,type,amount,description) VALUES(?,?,?,?,?)', (user['id'], category['id'], data['kind'], data['amount'], data['description']))
    await db.commit()
    await state.clear()
    today = datetime.now(ZoneInfo(user['timezone'])).date()
    start, end = bounds(today, today, user['timezone'])
    rows = await queries.transactions(db, user['id'], start, end)
    summary = await asyncio.to_thread(summarize, rows)
    await callback.answer('Сохранено')
    await callback.message.answer(f"✅ Операция сохранена\n━━━\n{category['icon']} {category['name']}: {money(data['amount'], user['currency'])}\n💰 Баланс за сегодня: {money(summary['balance'], user['currency'])}", reply_markup=home())
