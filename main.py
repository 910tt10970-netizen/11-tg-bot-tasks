"""Точка входа. Запуск из папки проекта:

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python main.py

В файле .env должна быть строка tg_token=... (токен от @BotFather).
Остановить бота: Ctrl+C в этом терминале.
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
from database.db import init_db
from handlers import router


async def main() -> None:
    # Логи в терминале помогают увидеть, что бот запустился и не упал.
    logging.basicConfig(level=logging.INFO)

    if not BOT_TOKEN:
        raise SystemExit(
            "Не найден токен. В файле .env добавьте строку tg_token=... "
            "Токен выдаёт @BotFather."
        )

    # Таблица tasks создаётся при старте, отдельный шаг не нужен.
    init_db()

    bot = Bot(token=BOT_TOKEN)
    # MemoryStorage хранит состояние «жду текст задачи», пока бот работает.
    dispatcher = Dispatcher(storage=MemoryStorage())
    dispatcher.include_router(router)

    # start_polling сам спрашивает у Telegram новые сообщения.
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
