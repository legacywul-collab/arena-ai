from __future__ import annotations
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import aiosqlite
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from app.keyboards.inline import menu
from app.states.fsm import SettingsState
from app.utils.formatters import SYMBOLS
router = Router()

async def show(message: Message, user: aiosqlite.Row) -> None:
    await message.answer(f"🔧 Настройки\n━━━\nВалюта: {user['currency']}\nЧасовой пояс: {user['timezone']}\nУведомления: {user['notify_time']}", reply_markup=menu([('💱 Валюта', 'setting:currency'), ('🌍 Часовой пояс', 'setting:timezone'), ('⏰ Время уведомлений', 'setting:time')]))

@router.message(Command('settings'))
async def command(message: Message, user: aiosqlite.Row) -> None: await show(message, user)

@router.callback_query(F.data == 'page:settings')
async def page(callback: CallbackQuery, user: aiosqlite.Row) -> None:
    await callback.answer(); await show(callback.message, user)

@router.callback_query(F.data == 'setting:currency')
async def currency_menu(callback: CallbackQuery) -> None:
    await callback.answer(); await callback.message.answer('💱 Выберите валюту:', reply_markup=menu([(f'{v} {k}', f'currency:{k}') for k, v in SYMBOLS.items()], 'page:settings'))

@router.callback_query(F.data.startswith('currency:'))
async def currency(callback: CallbackQuery, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    value = callback.data.split(':')[1]
    if value not in SYMBOLS: await callback.answer(); return
    await db.execute('UPDATE users SET currency=? WHERE id=?', (value, user['id'])); await db.commit()
    await callback.answer('Сохранено'); await callback.message.answer('✅ Валюта обновлена. Суммы не конвертируются.')

@router.callback_query(F.data.in_({'setting:timezone', 'setting:time'}))
async def edit(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    is_zone = callback.data.endswith('timezone')
    await state.set_state(SettingsState.timezone if is_zone else SettingsState.notify_time)
    await callback.answer(); await callback.message.answer('🌍 Введите часовой пояс IANA, например Europe/Moscow:' if is_zone else '⏰ Введите время в формате ЧЧ:ММ:')

@router.message(SettingsState.timezone)
async def zone(message: Message, state: FSMContext, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    value = (message.text or '').strip()
    try: ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError):
        await message.answer('⚠️ Неизвестный часовой пояс. Например: Europe/Moscow.'); return
    await db.execute('UPDATE users SET timezone=? WHERE id=?', (value, user['id'])); await db.commit(); await state.clear()
    await message.answer('✅ Часовой пояс обновлён.')

@router.message(SettingsState.notify_time)
async def notify_time(message: Message, state: FSMContext, db: aiosqlite.Connection, user: aiosqlite.Row) -> None:
    value = (message.text or '').strip()
    if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', value):
        await message.answer('⚠️ Введите время в формате ЧЧ:ММ.'); return
    await db.execute('UPDATE users SET notify_time=? WHERE id=?', (value, user['id'])); await db.commit(); await state.clear()
    await message.answer('✅ Время уведомлений обновлено.')
