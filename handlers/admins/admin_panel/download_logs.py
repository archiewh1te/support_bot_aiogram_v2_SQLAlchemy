import os

from aiogram import types
from aiogram.types import InputFile, InlineKeyboardButton
from sqlalchemy.ext.asyncio import AsyncSession

from loader import dp, bot
from filters import IsCallbackAdminCheck, IsCallbackPrivate

from aiogram.dispatcher import FSMContext
from state import LogsServerFSM

# Определяем количество логов на одной странице
LOGS_PAGE: int = 5


@dp.callback_query_handler(IsCallbackPrivate(), text='download_logs_chat')
async def download_logs_chat(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
    Обработчик для скачивания логов чатов.
    Args:
        call: types.CallbackQuery - Объект CallbackQuery
        session: AsyncSession - Сессия AsyncSession
    """
    await call.answer(cache_time=1)
    admin_filter = IsCallbackAdminCheck(session_pool=session)
    if await admin_filter.check(call):
        logs_file = InputFile('logs/chat_logs.log')
        await bot.send_document(call.message.chat.id, logs_file)


def get_all_logs() -> list:
    """
    Получение всех лог-файлов.
    Returns:
        list: Список имен файлов в директории
    """
    logs_dir = 'logs/server'
    return os.listdir(logs_dir)


@dp.callback_query_handler(IsCallbackPrivate(), text='download_logs_server')
async def get_logs_server(call: types.CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    """
    Обработчик для получения лог-файлов сервера.
    Args:
        call: types.CallbackQuery - Объект CallbackQuery
        session: AsyncSession - Сессия AsyncSession
        state: FSMContext - Объект FSMContext
    """
    await call.answer(cache_time=1)
    admin_filter = IsCallbackAdminCheck(session_pool=session)
    if await admin_filter.check(call):
        file_names = get_all_logs()
        await state.update_data(file_names=file_names, page_number=1)
        await show_server_logs_page(call, file_names, 1)
        await LogsServerFSM.WaitingForPage.set()


async def show_server_logs_page(call, file_names, page_number) -> None:
    """
    Отображение списка файлов на странице с заданным номером.
    Args:
    call: - Описание call
    file_names:  - Описание file_names
    page_number: int - Номер страницы
    """
    start_index = (page_number - 1) * LOGS_PAGE
    total_pages = -(-len(file_names) // LOGS_PAGE)  # Округление количества страниц вверх
    end_index = start_index + LOGS_PAGE
    logs_for_page = file_names[start_index:end_index]
    kb_all_server_log = types.InlineKeyboardMarkup(row_width=1)
    for file in logs_for_page:
        button = types.InlineKeyboardButton(f'📔 {file}', callback_data=file)
        kb_all_server_log.add(button)

    # Создание кнопок пагинации
    page_buttons = generate_page_buttons(page_number, total_pages)
    kb_all_server_log.row(*page_buttons)

    btn_cancel = InlineKeyboardButton(text='⬅ Назад', callback_data='logs')
    kb_all_server_log.add(btn_cancel)

    await call.message.edit_text('🗒 <b>Выберите лог для скачивания:</b> ', reply_markup=kb_all_server_log)


def generate_page_buttons(page_number: int, total_pages: int) -> list:
    """
    Генерация кнопок пагинации.
    Args:
    page_number: int - Номер страницы
    total_pages: int - Общее количество страниц
    Returns:
    list: Список кнопок пагинации
    """
    buttons = []
    if page_number > 1:
        buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"prev_logs_{page_number}"))
    buttons.append(InlineKeyboardButton(text=f'{page_number} / {total_pages}', callback_data='total_server_logs'))
    if page_number < total_pages:
        buttons.append(InlineKeyboardButton(text="▶️ Вперед", callback_data=f"next_logs_{page_number}"))
    return buttons


@dp.callback_query_handler(lambda call: call.data.startswith(('prev_logs', 'next_logs')),
                           state=LogsServerFSM.WaitingForPage)
async def process_page_button(call: types.CallbackQuery, state: FSMContext) -> None:
    """
    Обработка нажатия на кнопку пагинации.
    Args:
    call: types.CallbackQuery - Объект CallbackQuery
    state: FSMContext - Объект FSMContext
    """
    await call.answer(cache_time=1)
    page_number = int(call.data.split('_')[-1])

    if call.data.startswith('prev_logs'):
        page_number -= 1
    else:
        page_number += 1

    data = await state.get_data()
    file_names = data.get('file_names')
    await show_server_logs_page(call, file_names, page_number)
    await state.update_data(page_number=page_number)


@dp.callback_query_handler(IsCallbackPrivate(), state=LogsServerFSM.WaitingForPage)
async def download_logs_server(call: types.CallbackQuery, state: FSMContext) -> None:
    """
    Функция для скачивания лог-файла сервера.
    Args:
    call: types.CallbackQuery - Объект CallbackQuery
    state: FSMContext - Объект FSMContext
    """
    await call.answer(cache_time=1)
    logs_file = InputFile(f'logs/server/{call.data}')
    await bot.send_document(call.message.chat.id, logs_file)
    await state.finish()
