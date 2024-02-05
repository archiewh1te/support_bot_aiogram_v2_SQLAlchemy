from aiogram import types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.callback_data import CallbackData
from sqlalchemy.ext.asyncio import AsyncSession

from database.function.user_commands import select_all_users, update_status_reason, select_user
from loader import dp, bot
from filters import IsCallbackPrivate, IsCallbackAdminCheck

# ---------------------------------------БЛОК РАЗБАНА ПОЛЬЗОВАТЕЛЯ------------------------------------------------------

# CallbackData для функции снятия бана с пользователя
unban_user_callback = CallbackData("unban", "user_id")

# Определяем количество пользователей на одной странице
USERS_PER_PAGE = 5


@dp.callback_query_handler(IsCallbackPrivate(), text='unbanusers')
async def get_unbanned_user(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
        Обработчик снятия бана пользователей.

        Args:
            call: types.CallbackQuery - The CallbackQuery object triggering the handler.
            session: AsyncSession - The asynchronous session to work with the database.

        Returns:
            None
        """
    await call.answer(cache_time=1)
    # Получаем список пользователей
    admin_filter = IsCallbackAdminCheck(session_pool=session)
    if await admin_filter.check(call):
        users = await select_all_users(session=session)
        page_number = 1  # изначально отображаем первую страницу пользователей
        await show_users_page(call, users, page_number)


async def show_users_page(call, users, page_number) -> None:
    """
       Отображение списка пользователей на странице с заданным номером.

       Args:
           call: types.CallbackQuery - The CallbackQuery object triggering the handler.
           users: List - The list of users to be displayed.
           page_number: int - The number of the page to be displayed.

       Returns:
           None
       """
    start_index = (page_number - 1) * USERS_PER_PAGE
    end_index = start_index + USERS_PER_PAGE
    users_for_page = users[start_index:end_index]

    # Создание клавиатуры страницы
    kb_check_all_users = InlineKeyboardMarkup(row_width=1)
    for user in users:
        btn_profile = InlineKeyboardButton(text=f'👤 {user.famils} {user.username} ',
                                           callback_data=unban_user_callback.new(user_id=user.user_id))
        kb_check_all_users.add(btn_profile)

    # Создание кнопок пагинации
    total_pages = -(-len(users) // USERS_PER_PAGE)  # Округление количества страниц вверх
    page_buttons = generate_page_buttons(page_number, total_pages)
    kb_check_all_users.row(*page_buttons)

    btn_cancel = InlineKeyboardButton(text='⬅ Назад', callback_data='profile')
    kb_check_all_users.add(btn_cancel)
    await call.message.edit_text('<b>Выберите пользователя чтобы снять бан</b>:', reply_markup=kb_check_all_users)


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
        buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"prev_unban_page_{page_number}"))
    buttons.append(InlineKeyboardButton(text=f'{page_number} / {total_pages}', callback_data='total_check'))
    if page_number < total_pages:
        buttons.append(InlineKeyboardButton(text="▶️ Вперед", callback_data=f"next_unban_page_{page_number}"))
    return buttons


@dp.callback_query_handler(lambda query: query.data.startswith(('prev_unban', 'next_unban')))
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

    if call.data.startswith('prev_unban'):
        page_number -= 1
    else:
        page_number += 1

    users = await select_all_users(session=session)
    await show_users_page(call, users, page_number)


@dp.callback_query_handler(text_contains='unban')
async def unban_user(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
        Обработчик изменения статуса в БД.

        Args:
            call: types.CallbackQuery - The CallbackQuery object triggering the handler.
            session: AsyncSession - The asynchronous session to work with the database.

        Returns:
            None
        """
    await call.answer(cache_time=1)
    callback_data = call.data.split(":")
    user_id = callback_data[1]
    await update_status_reason(user_id=int(user_id), status='active', reason='no reason', session=session, commit=True)
    users = await select_user(user_id=int(user_id), session=session)
    await call.message.answer(
        f'✅ Вы успешно <b>разбанили</b> пользователя <b>{users.famils}</b> <b>{users.username}</b>!')
    await bot.send_message(user_id, f"⚠️ Администратор <b>разблокировал</b> Вас в боте!")

# -----------------------------------------КОНЕЦ БЛОКА РАЗБАНА ПОЛЬЗОВАТЕЛЯ---------------------------------------------
