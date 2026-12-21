from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation


def amount(text: str) -> float:
    """Parse a positive monetary value, accepting decimal commas and spaces."""
    try:
        value = Decimal(''.join(text.split()).replace(',', '.'))
        if not value.is_finite() or not 0 < value <= 1_000_000_000 or value.as_tuple().exponent < -2:
            raise ValueError
        return float(value)
    except (InvalidOperation, ValueError):
        raise ValueError("Введите сумму от 0,01 до 1 000 000 000, не более двух знаков после запятой.") from None


def date(text: str) -> str:
    """Parse a Russian date into ISO format."""
    return datetime.strptime(text.strip(), "%d.%m.%Y").date().isoformat()
