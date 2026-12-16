"""Команды списка задач: /add, /list, /list_csv и кнопки меню."""

import csv
import io

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, Message

from database.db import DEFAULT_CATEGORY, DEFAULT_STATUS, add_task, get_all_tasks
from keyboards.menu import BTN_ADD, BTN_CSV, BTN_LIST, MENU_TEXTS, main_menu

router = Router()

# Слишком длинный текст в одно сообщение Telegram всё равно не влезет.
MAX_TASK_LENGTH = 2000


class AddTask(StatesGroup):
    """Ожидание текста задачи.

    Состояние запоминается в памяти, пока бот запущен.
    Оно нужно, когда человек написал /add без текста задачи:
    следующее обычное сообщение мы сохраняем как задачу.
    """

    waiting_for_text = State()


def user_label(message: Message) -> str:
    """Имя автора задачи: @username, а если его нет — имя и id."""
    user = message.from_user
    if user is None:
        return "неизвестный"
    if user.username:
        return f"@{user.username}"
    return f"{user.full_name} (id {user.id})"


def format_tasks(tasks: list[dict]) -> str:
    """Собрать читаемый список для сообщения в чат."""
    lines = ["Общий список задач:", ""]
    for task in tasks:
        lines.append(f"{task['id']}. {task['text']}")
        lines.append(f"   кто добавил: {task['user']}")
        lines.append(f"   когда: {task['created_at']}")
        lines.append(f"   статус: {task['status']}")
        lines.append(f"   категория: {task['category']}")
        lines.append("")
    return "\n".join(lines).strip()


def tasks_to_csv(tasks: list[dict]) -> bytes:
    """Собрать CSV в памяти.

    utf-8-sig добавляет метку BOM в начало файла.
    Благодаря ей Excel на Windows правильно открывает русский текст.
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["id", "text", "user", "created_at", "Статус", "Категория"])
    for task in tasks:
        writer.writerow(
            [
                task["id"],
                task["text"],
                task["user"],
                task["created_at"],
                task["status"],
                task["category"],
            ]
        )
    return buffer.getvalue().encode("utf-8-sig")


async def send_long_text(message: Message, text: str) -> None:
    """Отправить текст кусками: у Telegram лимит около 4096 символов."""
    limit = 4000
    rest = text
    while rest:
        part = rest[:limit]
        if len(rest) > limit:
            cut = part.rfind("\n")
            if cut > 0:
                part = part[:cut]
        await message.answer(part, reply_markup=main_menu())
        rest = rest[len(part) :].lstrip("\n")


async def ask_for_text(message: Message, state: FSMContext) -> None:
    """Перейти в режим «жду текст задачи»."""
    await state.set_state(AddTask.waiting_for_text)
    await message.answer(
        "Напишите текст задачи одним сообщением.",
        reply_markup=main_menu(),
    )


async def save_task(message: Message, text: str, state: FSMContext) -> None:
    """Проверить текст и записать задачу в базу."""
    clean = text.strip()
    if not clean:
        await message.answer("Пустую задачу сохранить нельзя. Напишите текст.")
        return
    if len(clean) > MAX_TASK_LENGTH:
        await message.answer(
            f"Слишком длинно. Сократите текст до {MAX_TASK_LENGTH} символов."
        )
        return

    task_id = add_task(clean, user_label(message))
    await state.clear()

    preview = clean if len(clean) <= 200 else clean[:200] + "..."
    await message.answer(
        f"Задача №{task_id} сохранена:\n{preview}\n"
        f"Статус: {DEFAULT_STATUS}\n"
        f"Категория: {DEFAULT_CATEGORY}\n"
        "Поменять их можно командой /edit.",
        reply_markup=main_menu(),
    )


@router.message(Command("add"))
async def cmd_add(message: Message, command: CommandObject, state: FSMContext) -> None:
    """/add Текст — сохранить сразу. /add без текста — спросить следующим сообщением."""
    task_text = (command.args or "").strip()
    if not task_text:
        await ask_for_text(message, state)
        return
    await save_task(message, task_text, state)


@router.message(F.text == BTN_ADD)
async def btn_add(message: Message, state: FSMContext) -> None:
    """Кнопка «Добавить задачу» работает как /add без текста."""
    await ask_for_text(message, state)


@router.message(Command("list"))
@router.message(F.text == BTN_LIST)
async def cmd_list(message: Message, state: FSMContext) -> None:
    """Показать все задачи из базы обычным сообщением."""
    await state.clear()
    tasks = get_all_tasks()
    if not tasks:
        await message.answer(
            "Список пуст. Добавьте задачу командой /add или кнопкой внизу.",
            reply_markup=main_menu(),
        )
        return
    await send_long_text(message, format_tasks(tasks))


@router.message(Command("list_csv"))
@router.message(F.text == BTN_CSV)
async def cmd_list_csv(message: Message, state: FSMContext) -> None:
    """Прислать все задачи файлом tasks.csv."""
    await state.clear()
    tasks = get_all_tasks()
    document = BufferedInputFile(tasks_to_csv(tasks), filename="tasks.csv")
    if tasks:
        caption = f"Всего задач: {len(tasks)}"
    else:
        caption = "Задач пока нет. В файле только строка с названиями колонок."
    await message.answer_document(document, caption=caption, reply_markup=main_menu())


# Эти два обработчика стоят ниже команд.
# Пока бот ждёт текст, сообщение «Список задач» всё равно останется командой,
# а не новой задачей: фильтр ниже не пропускает текст кнопок.
@router.message(
    AddTask.waiting_for_text,
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def task_from_next_message(message: Message, state: FSMContext) -> None:
    """Поймать следующее сообщение, пока бот ждёт текст задачи."""
    await save_task(message, message.text or "", state)


@router.message(AddTask.waiting_for_text, ~F.text)
async def task_not_text(message: Message) -> None:
    """Стикер, фото и прочее — это не текст задачи."""
    await message.answer("Нужен текст задачи. Напишите её словами.")


@router.message(F.text)
async def unknown_message(message: Message) -> None:
    """Подсказка, если прислали обычный текст вне добавления задачи."""
    await message.answer(
        "Я понимаю команды /add, /list, /list_csv и /edit. "
        "Их же можно нажать кнопками внизу.",
        reply_markup=main_menu(),
    )
