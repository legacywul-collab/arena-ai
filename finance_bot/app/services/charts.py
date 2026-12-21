from __future__ import annotations

from io import BytesIO
from functools import wraps
from threading import Lock
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd


_plot_lock = Lock()


def synchronized(function):
    """Serialize access to matplotlib's process-wide state."""
    @wraps(function)
    def wrapper(*args, **kwargs):
        with _plot_lock:
            return function(*args, **kwargs)
    return wrapper


@synchronized
def chart(rows: list[dict], kind: str, tz: str = 'Europe/Moscow') -> BytesIO:
    """Render a PNG chart in memory; call from a worker thread."""
    with plt.style.context('dark_background'):
        fig, ax = plt.subplots(figsize=(8, 5), dpi=120)
        try:
            df = pd.DataFrame(rows)
            if not df.empty:
                df['day'] = pd.to_datetime(df['created_at'], utc=True).dt.tz_convert(tz).dt.strftime('%d.%m')
            if df.empty or (kind == 'pie' and df[df['type'] == 'expense'].empty):
                ax.text(.5, .5, 'Нет данных за период', ha='center', va='center', transform=ax.transAxes)
                ax.axis('off')
            elif kind == 'pie':
                data = df[df['type'] == 'expense'].groupby('category')['amount'].sum()
                ax.pie(data, labels=data.index, autopct='%1.1f%%', textprops={'fontsize': 9})
                ax.set_title('Расходы по категориям')
            else:
                df['signed'] = df['amount'].where(df['type'] == 'income', -df['amount'])
                grouped = df.groupby('day', sort=False)['signed'].sum()
                if kind == 'line':
                    ax.plot(grouped.index, grouped.cumsum(), marker='o')
                    ax.set_title('Накопительный баланс за период')
                else:
                    ax.bar(grouped.index, grouped, color=['#5bd6a1' if x >= 0 else '#ff7777' for x in grouped])
                    ax.set_title('Баланс по дням')
                ax.tick_params(axis='x', labelrotation=45, labelsize=8)
                ax.grid(alpha=.2)
            fig.tight_layout()
            result = BytesIO()
            fig.savefig(result, format='png')
            result.seek(0)
            return result
        finally:
            plt.close(fig)
