from app.services.classifier import classify

def test_classification():
    assert classify('Кофе и булочка', 'expense') == 'Еда'
    assert classify('Аванс', 'income') == 'Зарплата'
    assert classify('неизвестное', 'expense') is None
