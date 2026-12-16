"""Команда /edit: смена статуса и категории у уже сохранённой задачи.

При добавлении бот сам ставит «Новая» и «Без категории».
Здесь человек выбирает другие значения только кнопками,
чтобы в CSV не попадали случайные слова.
"""

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from database.db import CATEGORIES, STATUSES, get_task, update_task_field
from keyboards.menu import (
    BTN_CANCEL,
    BTN_EDIT,
    BTN_FIELD_CATEGORY,
    BTN_FIELD_STATUS,
    MENU_TEXTS,
    category_keyboard,
    field_keyboard,
    main_menu,
    status_keyboard,
)

router = Router()


class EditTask(StatesGroup):
    """Три шага изменения: номер, какое поле, новое значение."""

    waiting_for_id = State()
    waiting_for_field = State()
    waiting_for_value = State()


def parse_task_id(text: str) -> int | None:
    """Взять первое слово и проверить, что это номер: 1, 2, 15."""
    token = text.strip().split(maxsplit=1)[0] if text.strip() else ""
    if token.isdigit():
        return int(token)
    return None


def short_text(text: str) -> str:
    """Короткий кусок текста задачи для сообщения бота."""
    return text if len(text) <= 120 else text[:120] + "..."


async def begin_edit(message: Message, state: FSMContext, args: str) -> None:
    """Старт /edit. Номер можно передать сразу: /edit 2."""
    if not args.strip():
        await state.set_state(EditTask.waiting_for_id)
        await message.answer(
            "Напишите номер задачи из списка /list.",
            reply_markup=main_menu(),
        )
        return

    task_id = parse_task_id(args)
    if task_id is None:
        await state.set_state(EditTask.waiting_for_id)
        await message.answer(
            "Нужен номер задачи, например: /edit 2",
            reply_markup=main_menu(),
        )
        return
    await open_task(message, state, task_id)


async def open_task(message: Message, state: FSMContext, task_id: int) -> None:
    """Показать задачу и спросить, что менять."""
    task = get_task(task_id)
    if task is None:
        await state.set_state(EditTask.waiting_for_id)
        await message.answer(
            f"Задачи №{task_id} нет. Напишите другой номер или откройте /list.",
            reply_markup=main_menu(),
        )
        return

    await state.set_state(EditTask.waiting_for_field)
    await state.update_data(task_id=task["id"])
    await message.answer(
        f"Задача №{task['id']}: {short_text(task['text'])}\n"
        f"Статус: {task['status']}\n"
        f"Категория: {task['category']}\n\n"
        "Что меняем?",
        reply_markup=field_keyboard(),
    )


@router.message(Command("edit"))
async def cmd_edit(message: Message, command: CommandObject, state: FSMContext) -> None:
    """/edit — спросить номер. /edit 2 — сразу открыть задачу 2."""
    await begin_edit(message, state, command.args or "")


@router.message(F.text == BTN_EDIT)
async def btn_edit(message: Message, state: FSMContext) -> None:
    """Кнопка «Изменить задачу» работает как /edit без номера."""
    await begin_edit(message, state, "")


@router.message(
    EditTask.waiting_for_field,
    F.text == BTN_CANCEL,
)
@router.message(
    EditTask.waiting_for_value,
    F.text == BTN_CANCEL,
)
async def cancel_edit(message: Message, state: FSMContext) -> None:
    """Кнопка «Отмена» выходит из изменения и возвращает обычное меню."""
    await state.clear()
    await message.answer("Изменение отменено.", reply_markup=main_menu())


@router.message(
    EditTask.waiting_for_id,
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def task_id_from_message(message: Message, state: FSMContext) -> None:
    """Принять номер задачи отдельным сообщением."""
    task_id = parse_task_id(message.text or "")
    if task_id is None:
        await message.answer("Напишите только номер, например 2.")
        return
    await open_task(message, state, task_id)


@router.message(EditTask.waiting_for_field, F.text == BTN_FIELD_STATUS)
async def choose_status(message: Message, state: FSMContext) -> None:
    """Запомнить, что меняем статус, и показать четыре кнопки."""
    await state.set_state(EditTask.waiting_for_value)
    await state.update_data(field="status")
    await message.answer("Выберите статус.", reply_markup=status_keyboard())


@router.message(EditTask.waiting_for_field, F.text == BTN_FIELD_CATEGORY)
async def choose_category(message: Message, state: FSMContext) -> None:
    """Запомнить, что меняем категорию, и показать четыре кнопки."""
    await state.set_state(EditTask.waiting_for_value)
    await state.update_data(field="category")
    await message.answer("Выберите категорию.", reply_markup=category_keyboard())


@router.message(
    EditTask.waiting_for_field,
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS | {BTN_CANCEL}),
)
async def field_not_chosen(message: Message) -> None:
    """Человек написал свой текст вместо кнопок «Статус» и «Категория»."""
    await message.answer(
        "Нажмите «Статус» или «Категория».",
        reply_markup=field_keyboard(),
    )


@router.message(
    EditTask.waiting_for_value,
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def save_new_value(message: Message, state: FSMContext) -> None:
    """Записать выбранную кнопку в базу.

    Команды и кнопки меню в фильтр не входят, поэтому /list и «Скачать CSV»
    по-прежнему срабатывают и выходят из этого шага.
    """
    value = (message.text or "").strip()
    data = await state.get_data()
    field = data.get("field")
    task_id = data.get("task_id")
    if field not in {"status", "category"} or not isinstance(task_id, int):
        await state.clear()
        await message.answer("Начните снова командой /edit.", reply_markup=main_menu())
        return

    allowed = STATUSES if field == "status" else CATEGORIES
    field_title = "статус" if field == "status" else "категорию"
    keyboard = status_keyboard() if field == "status" else category_keyboard()

    if value == BTN_CANCEL:
        await state.clear()
        await message.answer("Изменение отменено.", reply_markup=main_menu())
        return

    if value not in allowed or task_id is None:
        await message.answer(
            f"Выберите {field_title} кнопкой.",
            reply_markup=keyboard,
        )
        return

    saved = update_task_field(task_id, field, value)
    await state.clear()
    if not saved:
        await message.answer(
            "Эту задачу уже не найти в списке.",
            reply_markup=main_menu(),
        )
        return

    task = get_task(task_id)
    if task is None:
        await message.answer(
            "Эту задачу уже не найти в списке.",
            reply_markup=main_menu(),
        )
        return

    await message.answer(
        f"Задача №{task_id} обновлена.\n"
        f"Статус: {task['status']}\n"
        f"Категория: {task['category']}",
        reply_markup=main_menu(),
    )
