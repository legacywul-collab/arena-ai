from openpyxl import load_workbook
from app.services.excel_export import make_excel

def test_export():
    rows = [{'created_at': '2025-01-01 12:00:00', 'type': 'expense', 'amount': 25.5, 'category': 'Еда', 'description': 'кофе'}]
    workbook = load_workbook(make_excel(rows))
    assert workbook.sheetnames == ['Операции', 'Сводка', 'График']
    assert workbook['Операции']['C2'].value == 25.5
    assert len(workbook['График']._images) == 1
