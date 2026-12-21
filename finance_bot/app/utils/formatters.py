from __future__ import annotations

SYMBOLS = {"RUB": "₽", "USD": "$", "EUR": "€", "KZT": "₸", "JPY": "¥"}


def money(value: float, currency: str = "RUB") -> str:
    """Format a monetary value with Russian separators."""
    number = f"{value:,.2f}".replace(",", " ").replace(".", ",")
    return f"{number} {SYMBOLS.get(currency, currency)}"
