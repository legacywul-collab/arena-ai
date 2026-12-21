from __future__ import annotations

RULES = {
    'expense': {'Еда': ('кофе', 'едa', 'еда', 'продукт', 'ресторан', 'кафе', 'обед'), 'Транспорт': ('такси', 'метро', 'бензин', 'автобус', 'топливо'), 'Жильё': ('аренда', 'квартир', 'коммунал'), 'Здоровье': ('аптек', 'врач', 'лекарств'), 'Развлечения': ('кино', 'игра', 'концерт'), 'Одежда': ('одежд', 'обувь'), 'Образование': ('курс', 'учеб'), 'Связь': ('телефон', 'интернет')},
    'income': {'Зарплата': ('зарплат', 'аванс', 'оклад'), 'Фриланс': ('фриланс', 'подработ'), 'Подарок': ('подарок',), 'Инвестиции': ('дивиденд', 'инвестици')},
}


def classify(description: str, kind: str) -> str | None:
    """Find the first matching category using case-insensitive keywords."""
    text = description.casefold()
    return next((category for category, words in RULES.get(kind, {}).items() if any(word in text for word in words)), None)
