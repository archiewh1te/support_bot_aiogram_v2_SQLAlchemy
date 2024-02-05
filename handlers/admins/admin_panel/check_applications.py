from aiogram import types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.callback_data import CallbackData
from sqlalchemy.ext.asyncio import AsyncSession
from database.function.applications_commands import select_all_apps, select_application
from loader import dp
from filters import IsCallbackAdminCheck, IsCallbackPrivate

# -------------------------------------БЛОК ВЫВОДА ВСЕХ АЙДИ И ПРОСМОТРА ЗАЯВОК-----------------------------------------

# CallbackData для функции списка заявок
listapp_callback = CallbackData("list_apps", "app_id")

# Определяем количество заявок на одной странице
APPS_PER_PAGE = 5


@dp.callback_query_handler(IsCallbackPrivate(), text='list_app')
async def get_list_app(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
    Обработчик для просмотра заявок.

    Args:
        call (types.CallbackQuery): The callback query received.
        session (AsyncSession): Async database session.

    Returns:
        None
    """
    await call.answer(cache_time=1)
    admin_filter = IsCallbackAdminCheck(session_pool=session)
    if await admin_filter.check(call):
        apps = await select_all_apps(session=session)
        page_number = 1  # изначально отображаем первую страницу заявок
        await show_apps_page(call, apps, page_number)


async def show_apps_page(call, apps, page_number: int) -> None:
    """
    Отображение списка пользователей на странице с заданным номером.

    Args:
        call: types.CallbackQuery - The CallbackQuery object triggering the handler.
        apps: List - The list of app to be displayed.
        page_number: int - The number of the page to be displayed.

    Returns:
         None
    """
    start_index = (page_number - 1) * APPS_PER_PAGE
    total_pages = -(-len(apps) // APPS_PER_PAGE)  # Округление количества страниц вверх
    end_index = start_index + APPS_PER_PAGE
    apps_for_page = apps[start_index:end_index]

    # Создание клавиатуры страницы
    kb_check_all_apps = InlineKeyboardMarkup(row_width=3)
    for app in apps_for_page:
        btn_profile = InlineKeyboardButton(
            text=f'#️⃣ {app.app_id} | {app.magazin} | {app.famils} {app.username} | {app.time_create_app}',
            callback_data=listapp_callback.new(app_id=app.app_id))
        kb_check_all_apps.add(btn_profile)

    # Создание кнопок пагинации
    page_buttons = generate_page_buttons(page_number, total_pages)
    kb_check_all_apps.row(*page_buttons)

    btn_cancel = InlineKeyboardButton(text='⬅ Назад', callback_data='applications')
    kb_check_all_apps.add(btn_cancel)

    await call.message.edit_text(f'<b>Выберите заявку для просмотра: </b>', reply_markup=kb_check_all_apps)


def generate_page_buttons(page_number: int, total_pages: int) -> list:
    """
    Создание кнопок пагинации для изменения страницы.

    Args:
        page_number (int): The current page number.
        total_pages (int): The total number of pages.

    Returns:
        list: The list of InlineKeyboardButton objects for pagination.
    """
    buttons = []
    if page_number > 1:
        buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"prev_list_{page_number}"))
    buttons.append(InlineKeyboardButton(text=f'{page_number} / {total_pages}', callback_data='total_listapp'))
    if page_number < total_pages:
        buttons.append(InlineKeyboardButton(text="▶️ Вперед", callback_data=f"next_list_{page_number}"))
    return buttons


@dp.callback_query_handler(lambda query: query.data.startswith(('prev_list', 'next_list')))
async def process_page_button(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
    Обработчик для перехода на предыдущую или следующую страницу.

    Args:
        call: types.CallbackQuery - The CallbackQuery object triggering the handler.
        session: AsyncSession - The asynchronous session to work with the database.

    Returns:
        None
    """
    await call.answer(cache_time=1)
    page_number = int(call.data.split('_')[-1])

    if call.data.startswith('prev_list'):
        await call.answer()
        page_number -= 1
    else:
        page_number += 1

    apps = await select_all_apps(session=session)
    await show_apps_page(call, apps, page_number)


@dp.callback_query_handler(text_contains='list_apps')
async def get_check_apps(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
    Обработчик вывода информации о заявке из БД.

    Args:
        call: types.CallbackQuery - The CallbackQuery object triggering the handler.
        session: AsyncSession - The asynchronous session to work with the database.

    Returns:
        None
    """
    await call.answer()
    callback_data = call.data.split(":")
    app_id = callback_data[1]
    app = await select_application(app_id=int(app_id), session=session)
    kb_del_info_apps = InlineKeyboardMarkup(row_width=1)
    btn_delete_info_apps = InlineKeyboardButton(text='⬅ Назад', callback_data='list_app')
    kb_del_info_apps.add(btn_delete_info_apps)
    await call.message.edit_text(text=f'🔎<b> Информарция о Заявке:</b>\n\n'
                                      f'<b>️#️⃣ Номер заявки:</b> {app.app_id}\n'
                                      f'🕘 <b>Время и дата:</b> <code>{app.time_create_app}</code>\n'
                                      f"<b>❗ Статус заявки:</b> {app.status}\n"
                                      f'<b>📍 NickName</b>: {app.tg_first_name}\n'
                                      f'<b>🆔 ID:</b> <code>{app.user_id}</code>\n'
                                      f'<b>👤 Фамилия</b>: {app.famils}\n'
                                      f'<b>👤 Имя</b>: {app.username}\n'
                                      f'<b>📞 Телефон</b>: {app.phone}\n'
                                      f'<b>🏢 Магазин</b>: {app.magazin}\n\n'
                                      f'<b>Текст</b>:\n {app.text_app}\n\n'
                                      f'<b>Кто отвечал:</b> <code>{app.by_admin}</code>\n'
                                      f'<b>Ответ от ТП</b>:\n {app.reply_text_admin}\n',
                                 reply_markup=kb_del_info_apps)

# ------------------------------------------------ КОНЕЦ БЛОКА СПИСКА ЗАЯВОК -------------------------------------------
