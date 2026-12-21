from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def menu(items: list[tuple[str, str]], back: str | None = 'home') -> InlineKeyboardMarkup:
    """Build a vertical inline keyboard with optional back navigation."""
    builder = InlineKeyboardBuilder()
    for text, callback in items:
        builder.button(text=text, callback_data=callback)
    if back:
        builder.button(text='⬅️ Назад', callback_data=back)
    builder.adjust(1)
    return builder.as_markup()


def home() -> InlineKeyboardMarkup:
    """Return the main navigation."""
    return menu([('➕ Доход', 'add:income'), ('➖ Расход', 'add:expense'), ('📊 Статистика', 'page:stats'), ('📈 Графики', 'page:graph'), ('🎯 Цели', 'page:goals'), ('💳 Бюджет', 'page:budget'), ('📥 Экспорт', 'page:export'), ('⚙️ Категории', 'page:categories'), ('🔧 Настройки', 'page:settings')], None)


def periods(prefix: str) -> InlineKeyboardMarkup:
    """Return period selection buttons."""
    return menu([('☀️ Сегодня', f'{prefix}:today'), ('📅 Неделя', f'{prefix}:week'), ('🗓 Месяц', f'{prefix}:month'), ('📆 Произвольный период', f'{prefix}:custom')])
