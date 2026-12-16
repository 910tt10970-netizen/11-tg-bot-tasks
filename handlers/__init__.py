"""Сборка всех обработчиков в один роутер.

Роутер — это набор команд и сообщений, на которые бот умеет отвечать.
main.py подключает сюда один общий роутер, а не каждый файл по отдельности.
"""

from aiogram import Router

from handlers.edit import router as edit_router
from handlers.start import router as start_router
from handlers.tasks import router as tasks_router

# Сначала приветствие, потом изменение задачи, потом остальные команды.
# В tasks.py в конце есть обработчик «любой текст».
# Он должен стоять последним, иначе перехватит номер задачи и кнопки /edit.
router = Router()
router.include_router(start_router)
router.include_router(edit_router)
router.include_router(tasks_router)
