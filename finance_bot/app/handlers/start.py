from __future__ import annotations
from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from app.keyboards.inline import home, menu

router = Router()


@router.message(CommandStart())
async def start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer('💰 Финансовый трекер\n━━━\nУчитывайте доходы и расходы, следите за целями и бюджетом. Нажмите «Начать».', reply_markup=menu([('🚀 Начать', 'home')], None))


@router.message(Command('help'))
async def help_command(message: Message) -> None:
    await message.answer('💡 Команды\n━━━\n/add — операция\n/stats — статистика\n/graph — графики\n/goals — цели\n/budget — бюджет\n/export — Excel\n/categories — категории\n/settings — настройки\n/cancel — отмена')


@router.message(Command('cancel'))
async def cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer('✅ Действие отменено.', reply_markup=home())


@router.callback_query(F.data == 'home')
async def home_callback(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    if callback.message:
        await callback.message.answer('💰 Главное меню\n━━━\nВыберите действие:', reply_markup=home())


@router.message(Command('add'))
async def add_menu(message: Message) -> None:
    await message.answer('💰 Выберите тип операции:', reply_markup=menu([('➕ Доход', 'add:income'), ('➖ Расход', 'add:expense')]))
