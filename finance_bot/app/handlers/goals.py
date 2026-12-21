from __future__ import annotations
import aiosqlite
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from app.database.queries import all_rows, one
from app.keyboards.inline import home, menu
from app.states.fsm import Goal
from app.utils.validators import amount, date
from app.utils.formatters import money
router = Router()


async def listing(message: Message, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    rows = await all_rows(db, 'SELECT * FROM goals WHERE user_id=? ORDER BY id DESC', (user['id'],))
    lines = []
    buttons = [('➕ Создать цель', 'goal:new')]
    for row in rows:
        progress = min(100, row['current_amount'] / row['target_amount'] * 100)
        filled = min(5, int(progress / 20))
        lines.append(f"🎯 {row['title']}\n{'▰' * filled}{'▱' * (5-filled)} {progress:.0f}% — {money(row['current_amount'], user['currency'])} / {money(row['target_amount'], user['currency'])}" + (f"\n📆 {row['deadline']}" if row['deadline'] else ''))
        if not row['is_completed']:
            buttons.append((f"💰 Внести: {row['title'][:25]}", f"goal:deposit:{row['id']}"))
    await message.answer('🎯 Ваши цели\n━━━\n' + ('\n\n'.join(lines) if lines else 'Пока нет целей.'), reply_markup=menu(buttons))

@router.message(Command('goals'))
async def goals_command(message: Message, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    await listing(message, db, user)

@router.callback_query(F.data == 'page:goals')
async def goals_page(callback: CallbackQuery, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    await callback.answer(); await listing(callback.message, db, user)

@router.callback_query(F.data == 'goal:new')
async def goal_new(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear(); await state.set_state(Goal.title); await callback.answer()
    await callback.message.answer('🎯 Введите название цели:')

@router.message(Goal.title)
async def goal_title(message: Message, state: FSMContext) -> None:
    title = (message.text or '').strip()
    if not title or len(title) > 100:
        await message.answer('⚠️ Название должно содержать от 1 до 100 символов.'); return
    await state.update_data(title=title); await state.set_state(Goal.target)
    await message.answer('💵 Введите целевую сумму:')

@router.message(Goal.target)
async def goal_target(message: Message, state: FSMContext) -> None:
    try: value = amount(message.text or '')
    except ValueError as exc:
        await message.answer(f'⚠️ {exc}'); return
    await state.update_data(target=value); await state.set_state(Goal.deadline)
    await message.answer('📆 Введите дедлайн ДД.ММ.ГГГГ или «-», чтобы пропустить:')

@router.message(Goal.deadline)
async def goal_deadline(message: Message, state: FSMContext, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    try: deadline = None if (message.text or '').strip() == '-' else date(message.text or '')
    except ValueError:
        await message.answer('⚠️ Введите дату ДД.ММ.ГГГГ или «-».'); return
    data = await state.get_data()
    await db.execute('INSERT INTO goals(user_id,title,target_amount,deadline) VALUES(?,?,?,?)', (user['id'], data['title'], data['target'], deadline))
    await db.commit(); await state.clear()
    await message.answer('✅ Цель создана.', reply_markup=home())

@router.callback_query(F.data.startswith('goal:deposit:'))
async def deposit_start(callback: CallbackQuery, state: FSMContext, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    goal_id = int(callback.data.split(':')[2])
    row = await one(db, 'SELECT id FROM goals WHERE id=? AND user_id=? AND is_completed=0', (goal_id, user['id']))
    if not row:
        await callback.answer('Цель недоступна', show_alert=True); return
    await state.clear(); await state.update_data(goal_id=goal_id); await state.set_state(Goal.contribution)
    await callback.answer(); await callback.message.answer('💵 Введите сумму взноса:')

@router.message(Goal.contribution)
async def deposit(message: Message, state: FSMContext, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    try: value = amount(message.text or '')
    except ValueError as exc:
        await message.answer(f'⚠️ {exc}'); return
    data = await state.get_data()
    await db.execute('BEGIN IMMEDIATE')
    row = await one(db, 'SELECT * FROM goals WHERE id=? AND user_id=? AND is_completed=0', (data['goal_id'], user['id']))
    if not row:
        await db.rollback(); await state.clear(); await message.answer('⚠️ Цель недоступна.'); return
    completed = row['current_amount'] + value >= row['target_amount']
    await db.execute('INSERT INTO goal_contributions(goal_id,amount) VALUES(?,?)', (row['id'], value))
    await db.execute('UPDATE goals SET current_amount=current_amount+?,is_completed=? WHERE id=? AND user_id=?', (value, int(completed), row['id'], user['id']))
    await db.commit(); await state.clear()
    await message.answer('🎉 Цель достигнута!' if completed else '✅ Взнос сохранён.', reply_markup=home())
