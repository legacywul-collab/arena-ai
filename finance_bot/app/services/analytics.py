from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
import pandas as pd


def bounds(start: date, end: date, tz: str) -> tuple[str, str]:
    """Convert inclusive local dates into a half-open UTC interval."""
    zone = ZoneInfo(tz)
    a = datetime.combine(start, time.min, zone).astimezone(timezone.utc)
    b = datetime.combine(end + timedelta(days=1), time.min, zone).astimezone(timezone.utc)
    return a.strftime('%Y-%m-%d %H:%M:%S'), b.strftime('%Y-%m-%d %H:%M:%S')


def summarize(rows: list[dict]) -> dict:
    """Compute totals and top expense categories with pandas."""
    if not rows:
        return {'income': 0.0, 'expense': 0.0, 'balance': 0.0, 'count': 0, 'average': 0.0, 'top': {}}
    df = pd.DataFrame(rows)
    income = float(df.loc[df['type'] == 'income', 'amount'].sum())
    expenses = df.loc[df['type'] == 'expense']
    expense = float(expenses['amount'].sum())
    return {'income': income, 'expense': expense, 'balance': income - expense, 'count': len(df), 'average': float(expenses['amount'].mean()) if len(expenses) else 0.0, 'top': expenses.groupby('category')['amount'].sum().sort_values(ascending=False).head(3).to_dict()}
