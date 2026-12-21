import pytest
from app.database.db import connect, init_db
from app.database.queries import ensure_user, categories, transactions


@pytest.mark.asyncio
async def test_user_and_transaction(tmp_path):
    path = str(tmp_path / 'test.db')
    await init_db(path)
    db = await connect(path)
    try:
        user = await ensure_user(db, 42, 'alice')
        again = await ensure_user(db, 42, 'alice')
        assert user['id'] == again['id']
        cats = await categories(db, user['id'], 'expense')
        assert len(cats) == 9
        await db.execute('INSERT INTO transactions(user_id,category_id,type,amount,description) VALUES(?,?,?,?,?)', (user['id'], cats[0]['id'], 'expense', 12.5, 'кофе'))
        await db.commit()
        rows = await transactions(db, user['id'], '2000-01-01 00:00:00', '2100-01-01 00:00:00')
        assert rows[0]['category'] == 'Еда'
        assert rows[0]['amount'] == 12.5
    finally:
        await db.close()
