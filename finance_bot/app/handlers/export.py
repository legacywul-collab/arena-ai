from __future__ import annotations
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from app.handlers.stats import display_periods
router = Router()

@router.message(Command('export'))
async def export_command(message: Message) -> None:
    await display_periods(message, 'export')

@router.callback_query(F.data == 'page:export')
async def export_page(callback: CallbackQuery) -> None:
    await callback.answer()
    await display_periods(callback.message, 'export')
