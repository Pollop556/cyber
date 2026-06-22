# database.py — подключение к БД и инициализация схемы (SQLAlchemy + SQLite)
import os
import sqlite3
from sqlalchemy import create_engine, text, event
from sqlalchemy.orm import sessionmaker, Session

from config import settings

# Папка data/ рядом с этим файлом — всегда используем её
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_DATA_DIR = os.path.join(_BASE_DIR, "data")
os.makedirs(_DATA_DIR, exist_ok=True)

DB_PATH = os.path.join(_DATA_DIR, "cyberarena.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(
    DATABASE_URL,
    connect_args={
        "check_same_thread": False,
        "detect_types": sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES,
    },
    echo=False,
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_conn, connection_record):
    """Включаем WAL-режим для надёжности."""
    dbapi_conn.execute("PRAGMA journal_mode=WAL")


def parse_dt(value):
    """Конвертирует строку даты из SQLite в объект datetime (или возвращает как есть)."""
    if value is None:
        return None
    if hasattr(value, "strftime"):
        return value  # уже datetime
    from datetime import datetime
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(str(value), fmt)
        except ValueError:
            continue
    return value  # вернём строку если не распарсилось

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_conn() -> Session:
    """Создаёт сессию SQLAlchemy."""
    return SessionLocal()


def init_db():
    """Создаёт все таблицы, если они ещё не существуют."""
    try:
        with engine.connect() as con:
            con.execute(text("""
                CREATE TABLE IF NOT EXISTS users (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    steam_id    TEXT UNIQUE NOT NULL,
                    username    TEXT,
                    avatar      TEXT,
                    profile_url TEXT,
                    country     TEXT,
                    balance     INTEGER DEFAULT 0,
                    is_admin    INTEGER DEFAULT 0,
                    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """))

            con.execute(text("""
                CREATE TABLE IF NOT EXISTS tournaments (
                    id           INTEGER PRIMARY KEY AUTOINCREMENT,
                    title        TEXT NOT NULL,
                    game         TEXT NOT NULL,
                    mode         TEXT DEFAULT '5vs5',
                    image        TEXT,
                    status       TEXT DEFAULT 'upcoming',
                    prize_pool   INTEGER DEFAULT 0,
                    max_players  INTEGER DEFAULT 16,
                    start_date   TIMESTAMP,
                    description  TEXT,
                    host         TEXT,
                    created_by   INTEGER,
                    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """))

            con.execute(text("""
                CREATE TABLE IF NOT EXISTS game_history (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id         INTEGER NOT NULL,
                    game_name       TEXT NOT NULL,
                    tournament_name TEXT,
                    result          TEXT,
                    prize           INTEGER DEFAULT 0,
                    played_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """))

            con.execute(text("""
                CREATE TABLE IF NOT EXISTS tournament_registrations (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id         INTEGER NOT NULL,
                    tournament_name TEXT NOT NULL,
                    game_name       TEXT NOT NULL,
                    status          TEXT DEFAULT 'pending',
                    registered_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """))

            con.execute(text("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id               INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id          INTEGER NOT NULL,
                    amount           INTEGER NOT NULL,
                    transaction_type TEXT NOT NULL,
                    description      TEXT,
                    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """))

            con.execute(text("""
                CREATE TABLE IF NOT EXISTS reviews (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id    INTEGER NOT NULL,
                    rating     INTEGER NOT NULL,
                    text       TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """))

            con.execute(text("""
                CREATE TABLE IF NOT EXISTS contact_requests (
                    id           INTEGER PRIMARY KEY AUTOINCREMENT,
                    name         TEXT NOT NULL,
                    contact_type TEXT NOT NULL,
                    contact_val  TEXT NOT NULL,
                    message      TEXT NOT NULL,
                    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """))

            con.commit()

        print("✅ База данных успешно инициализирована")

    except Exception as e:
        print(f"❌ Ошибка при инициализации БД: {e}")
