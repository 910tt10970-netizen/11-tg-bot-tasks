"""Настройки бота.

Здесь мы читаем токен из файла .env и задаём путь к базе данных.
Токен нельзя писать прямо в код: файл .env не попадает в git.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Папка проекта — та, где лежит этот файл.
BASE_DIR = Path(__file__).resolve().parent

# Подхватываем переменные из .env, даже если бота запустили не из этой папки.
load_dotenv(BASE_DIR / ".env")

# В .env должна быть строка: tg_token=123456:ABC...
BOT_TOKEN = os.getenv("tg_token", "").strip()

# Файл базы появится сам при первом запуске.
DB_PATH = BASE_DIR / "tasks.db"
