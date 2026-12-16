"""Кнопки под полем ввода.

Нажатие кнопки отправляет боту обычное сообщение с её текстом.
Поэтому текст кнопки и текст, который ловит обработчик, должны совпадать.
"""

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

from database.db import CATEGORIES, STATUSES

BTN_ADD = "Добавить задачу"
BTN_EDIT = "Изменить задачу"
BTN_LIST = "Список задач"
BTN_CSV = "Скачать CSV"
BTN_CANCEL = "Отмена"
BTN_FIELD_STATUS = "Статус"
BTN_FIELD_CATEGORY = "Категория"

# Тексты главного меню. Их нельзя случайно сохранить как текст задачи.
MENU_TEXTS = {BTN_ADD, BTN_EDIT, BTN_LIST, BTN_CSV}


def main_menu() -> ReplyKeyboardMarkup:
    """Клавиатура, которую показываем после /start и в ответах бота."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_ADD), KeyboardButton(text=BTN_EDIT)],
            [KeyboardButton(text=BTN_LIST), KeyboardButton(text=BTN_CSV)],
        ],
        resize_keyboard=True,
    )


def field_keyboard() -> ReplyKeyboardMarkup:
    """Выбор: меняем статус или категорию."""
    return _choice_keyboard((BTN_FIELD_STATUS, BTN_FIELD_CATEGORY))


def status_keyboard() -> ReplyKeyboardMarkup:
    """Четыре допустимых статуса."""
    return _choice_keyboard(STATUSES)


def category_keyboard() -> ReplyKeyboardMarkup:
    """Четыре допустимые категории."""
    return _choice_keyboard(CATEGORIES)


def _choice_keyboard(options: tuple[str, ...]) -> ReplyKeyboardMarkup:
    """Сложить подписи по две в ряд и добавить «Отмена» отдельной строкой."""
    rows: list[list[KeyboardButton]] = []
    pair: list[KeyboardButton] = []
    for option in options:
        pair.append(KeyboardButton(text=option))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)
    rows.append([KeyboardButton(text=BTN_CANCEL)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)
