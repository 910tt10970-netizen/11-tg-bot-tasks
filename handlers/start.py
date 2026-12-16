"""Команда /start."""

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from keyboards.menu import main_menu

router = Router()

WELCOME_TEXT = (
    "Привет! Я бот общего списка задач.\n\n"
    "Как добавить задачу:\n"
    "/add Купить молоко\n"
    "или кнопка «Добавить задачу», а следующим сообщением — текст.\n\n"
    "/list — показать все задачи\n"
    "/list_csv — прислать тот же список файлом CSV\n\n"
    "Новая задача получает статус «Новая» и категорию «Без категории».\n"
    "Поменять их: /edit и кнопка «Изменить задачу».\n"
    "Статусы: Новая, В работе, Готово, Отменена.\n"
    "Категории: Работа, Учёба, Личное, Другое."
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    """Поприветствовать и показать кнопки.

    state.clear() сбрасывает ожидание текста задачи, если человек
    нажал /start посреди добавления.
    """
    await state.clear()
    await message.answer(WELCOME_TEXT, reply_markup=main_menu())
