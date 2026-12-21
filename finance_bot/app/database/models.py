from __future__ import annotations

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, tg_id INTEGER UNIQUE NOT NULL, username TEXT, currency TEXT NOT NULL DEFAULT 'RUB', timezone TEXT NOT NULL DEFAULT 'Europe/Moscow', notify_time TEXT NOT NULL DEFAULT '21:00', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS categories (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), name TEXT NOT NULL, type TEXT NOT NULL CHECK(type IN ('income','expense')), icon TEXT NOT NULL, is_default INTEGER NOT NULL DEFAULT 0, UNIQUE(user_id,name,type));
CREATE TABLE IF NOT EXISTS transactions (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), category_id INTEGER NOT NULL REFERENCES categories(id), type TEXT NOT NULL CHECK(type IN ('income','expense')), amount REAL NOT NULL CHECK(amount > 0), description TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS goals (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), title TEXT NOT NULL, target_amount REAL NOT NULL CHECK(target_amount > 0), current_amount REAL NOT NULL DEFAULT 0, deadline TEXT, is_completed INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS goal_contributions (id INTEGER PRIMARY KEY, goal_id INTEGER NOT NULL REFERENCES goals(id), amount REAL NOT NULL CHECK(amount > 0), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS budgets (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), category_id INTEGER REFERENCES categories(id), monthly_limit REAL NOT NULL CHECK(monthly_limit > 0), month TEXT NOT NULL, notified_80 INTEGER NOT NULL DEFAULT 0, notified_100 INTEGER NOT NULL DEFAULT 0);
CREATE UNIQUE INDEX IF NOT EXISTS idx_budget_unique ON budgets(user_id, ifnull(category_id, 0), month);
CREATE TABLE IF NOT EXISTS notifications_log (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), type TEXT NOT NULL, sent_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS idx_transactions_user_date ON transactions(user_id, created_at);
CREATE INDEX IF NOT EXISTS idx_categories_user ON categories(user_id, type);
CREATE INDEX IF NOT EXISTS idx_goals_user ON goals(user_id);
CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications_log(user_id, type, sent_at);
"""
