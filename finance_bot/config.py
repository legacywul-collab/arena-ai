from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Configuration loaded from the project environment."""
    bot_token: str
    database_path: str = "data/finance.db"

    @classmethod
    def load(cls) -> Settings:
        load_dotenv(Path(__file__).parent / ".env")
        token = os.getenv("BOT_TOKEN", "")
        if not token:
            raise ValueError("Укажите BOT_TOKEN в .env")
        return cls(token, os.getenv("DATABASE_PATH", "data/finance.db"))
