from __future__ import annotations
import aiosqlite
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from app.database import queries
from app.keyboards.inline import menu
from app.states.fsm import Category
router = Router()

async def listing(message: Message, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    rows = await queries.categories(db, user['id'])
    buttons = [('➕ Категория дохода', 'catnew:income'), ('➖ Категория расхода', 'catnew:expense')]
    buttons += [(f"🗑 {r['icon']} {r['name']} ({'доход' if r['type'] == 'income' else 'расход'})", f"catdel:{r['id']}") for r in rows if not r['is_default']]
    await message.answer('⚙️ Категории\n━━━\nДобавьте категорию или выберите свою для удаления.', reply_markup=menu(buttons))

@router.message(Command('categories'))
async def command(message: Message, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    await listing(message, db, user)

@router.callback_query(F.data == 'page:categories')
async def page(callback: CallbackQuery, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    await callback.answer(); await listing(callback.message, db, user)

@router.callback_query(F.data.startswith('catnew:'))
async def new(callback: CallbackQuery, state: FSMContext) -> None:
    kind = callback.data.split(':')[1]
    if kind not in ('income', 'expense'):
        await callback.answer(); return
    await state.clear(); await state.update_data(kind=kind); await state.set_state(Category.name)
    await callback.answer(); await callback.message.answer('🏷 Введите название категории (до 40 символов):')

@router.message(Category.name)
async def save(message: Message, state: FSMContext, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    name = (message.text or '').strip()
    if not 1 <= len(name) <= 40:
        await message.answer('⚠️ Введите название длиной от 1 до 40 символов.'); return
    data = await state.get_data()
    try:
        await db.execute('INSERT INTO categories(user_id,name,type,icon) VALUES(?,?,?,?)', (user['id'], name, data['kind'], '🏷'))
        await db.commit()
    except aiosqlite.IntegrityError:
        await db.rollback(); await message.answer('⚠️ Такая категория уже существует.'); return
    await state.clear(); await message.answer('✅ Категория добавлена.'); await listing(message, db, user)

@router.callback_query(F.data.startswith('catdel:'))
async def delete(callback: CallbackQuery, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    try:
        cursor = await db.execute('DELETE FROM categories WHERE id=? AND user_id=? AND is_default=0', (int(callback.data.split(':')[1]), user['id']))
        await db.commit()
    except aiosqlite.IntegrityError:
        await db.rollback(); await callback.answer('Категория используется в операциях или бюджете.', show_alert=True); return
    await callback.answer('Удалено' if cursor.rowcount else 'Категория недоступна')
    await listing(callback.message, db, user)
