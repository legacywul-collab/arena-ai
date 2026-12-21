from datetime import date
from app.services.analytics import bounds, summarize
from app.utils.validators import amount

def test_analytics():
    rows = [{'type': 'expense', 'amount': 50., 'category': 'Еда'}, {'type': 'income', 'amount': 100., 'category': 'Зарплата'}]
    assert summarize(rows)['balance'] == 50
    assert summarize(rows)['top'] == {'Еда': 50.}
    assert summarize([])['count'] == 0
    assert amount('1 250,50') == 1250.5

def test_timezone_bounds():
    assert bounds(date(2025, 1, 1), date(2025, 1, 1), 'Europe/Moscow') == ('2024-12-31 21:00:00', '2025-01-01 21:00:00')
