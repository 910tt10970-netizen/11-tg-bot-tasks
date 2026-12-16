"""Работа с SQLite.

Таблица tasks:
    id         — номер задачи, база ставит его сама
    text       — текст задачи
    user       — кто добавил (имя в Telegram)
    created_at — когда добавили, время компьютера, где запущен бот
    status     — статус: Новая, В работе, Готово, Отменена
    category   — категория: Без категории, Работа, Учёба, Личное, Другое
"""

import sqlite3
from datetime import datetime

from config import DB_PATH

# Новая задача всегда начинается с этих значений.
# Поменять их можно командой /edit, произвольный текст в базу не пишем.
DEFAULT_STATUS = "Новая"
DEFAULT_CATEGORY = "Без категории"
STATUSES = ("Новая", "В работе", "Готово", "Отменена")
CATEGORIES = ("Работа", "Учёба", "Личное", "Другое")


def _connect() -> sqlite3.Connection:
    """Открыть базу и научить её отдавать строки по именам колонок."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    """Создать таблицу, если её ещё нет. Повторный запуск ничего не ломает."""
    connection = _connect()
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                user TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Новая',
                category TEXT NOT NULL DEFAULT 'Без категории'
            )
            """
        )
        # База, созданная раньше, этой пары колонок не имеет.
        # CREATE TABLE её не допишет, поэтому добавляем колонки отдельно.
        existing = {
            row["name"] for row in connection.execute("PRAGMA table_info(tasks)")
        }
        if "status" not in existing:
            connection.execute(
                "ALTER TABLE tasks ADD COLUMN status TEXT NOT NULL DEFAULT 'Новая'"
            )
        if "category" not in existing:
            connection.execute(
                "ALTER TABLE tasks ADD COLUMN category TEXT NOT NULL DEFAULT 'Без категории'"
            )
        connection.commit()
    finally:
        connection.close()


def add_task(
    text: str,
    user: str,
    status: str = DEFAULT_STATUS,
    category: str = DEFAULT_CATEGORY,
) -> int:
    """Сохранить задачу и вернуть её номер.

    Знак ? в запросе — это плейсхолдер. Текст подставляет sqlite3,
    поэтому кавычки в задаче не могут сломать запрос.
    Статус и категория при создании всегда значения по умолчанию.
    """
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    connection = _connect()
    try:
        cursor = connection.execute(
            """
            INSERT INTO tasks (text, user, created_at, status, category)
            VALUES (?, ?, ?, ?, ?)
            """,
            (text, user, created_at, status, category),
        )
        connection.commit()
        return int(cursor.lastrowid)
    finally:
        connection.close()


def get_all_tasks() -> list[dict]:
    """Вернуть все задачи от старых к новым, каждую — обычным словарём."""
    connection = _connect()
    try:
        rows = connection.execute(
            """
            SELECT id, text, user, created_at, status, category
            FROM tasks
            ORDER BY id
            """
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def get_task(task_id: int) -> dict | None:
    """Одна задача по номеру. None — такого номера нет."""
    connection = _connect()
    try:
        row = connection.execute(
            """
            SELECT id, text, user, created_at, status, category
            FROM tasks
            WHERE id = ?
            """,
            (task_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


def update_task_field(task_id: int, field: str, value: str) -> bool:
    """Поменять статус или категорию. False — задачи с таким номером нет.

    Имя колонки сюда приходит только из кода бота, не из сообщения человека.
    Поэтому в запрос его можно подставить, а значение — только через ?.
    """
    if field not in {"status", "category"}:
        raise ValueError(f"Нельзя менять поле {field}")
    connection = _connect()
    try:
        cursor = connection.execute(
            f"UPDATE tasks SET {field} = ? WHERE id = ?",
            (value, task_id),
        )
        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()
