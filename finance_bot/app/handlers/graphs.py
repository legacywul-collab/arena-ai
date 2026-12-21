from __future__ import annotations
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from app.handlers.stats import display_periods
router = Router()

@router.message(Command('graph'))
async def graph_command(message: Message) -> None:
    await display_periods(message, 'graph')

@router.callback_query(F.data == 'page:graph')
async def graph_page(callback: CallbackQuery) -> None:
    await callback.answer()
    await display_periods(callback.message, 'graph')
