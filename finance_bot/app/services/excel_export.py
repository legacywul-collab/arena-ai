from __future__ import annotations

from io import BytesIO
import pandas as pd
from openpyxl.drawing.image import Image
from app.services.charts import chart


def make_excel(rows: list[dict], tz: str = 'Europe/Moscow') -> BytesIO:
    """Build an XLSX workbook and embedded PNG in memory."""
    df = pd.DataFrame(rows, columns=['created_at', 'type', 'amount', 'category', 'description'])
    if not df.empty:
        df['created_at'] = pd.to_datetime(df['created_at'], utc=True).dt.tz_convert(tz).dt.strftime('%d.%m.%Y %H:%M')
        df['type'] = df['type'].map({'income': 'Доход', 'expense': 'Расход'})
        summary = df.groupby(['type', 'category'], as_index=False)['amount'].sum()
        total = df.groupby('type', as_index=False)['amount'].sum().assign(category='Итого')
        summary = pd.concat([summary, total], ignore_index=True)
    else:
        summary = pd.DataFrame(columns=['type', 'category', 'amount'])
    png = chart(rows, 'pie', tz)
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.rename(columns={'created_at': 'Дата', 'type': 'Тип', 'amount': 'Сумма', 'category': 'Категория', 'description': 'Описание'}).to_excel(writer, sheet_name='Операции', index=False)
        summary.rename(columns={'type': 'Тип', 'category': 'Категория', 'amount': 'Сумма'}).to_excel(writer, sheet_name='Сводка', index=False)
        sheet = writer.book.create_sheet('График')
        sheet.add_image(Image(png), 'A1')
    output.seek(0)
    return output
