from __future__ import annotations
from aiogram.fsm.state import State, StatesGroup


class Transaction(StatesGroup):
    amount = State()
    description = State()
    category = State()


class Period(StatesGroup):
    start = State()
    end = State()


class Goal(StatesGroup):
    title = State()
    target = State()
    deadline = State()
    contribution = State()


class Budget(StatesGroup):
    amount = State()


class Category(StatesGroup):
    name = State()


class SettingsState(StatesGroup):
    timezone = State()
    notify_time = State()
