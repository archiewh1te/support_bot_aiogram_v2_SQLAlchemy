from aiogram import types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.callback_data import CallbackData
from sqlalchemy.ext.asyncio import AsyncSession

from database.function.user_commands import select_all_users, delete_user
from filters import IsCallbackPrivate, IsCallbackAdminCheck
from loader import dp


# ---------------------------- БЛОК УДАЛЕНИЯ ПОЛЬЗОВАТЕЛЯ ИЗ БД --------------------------------------------------------

# CallbackData для функции удаления пользователя
del_user_callback = CallbackData("delete_user", "user_id")

# Определяем количество пользователей на одной странице
USERS_PER_PAGE = 5


@dp.callback_query_handler(IsCallbackPrivate(), text='delete_users')
async def get_del_users(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
        Обработчик для просмотра профиля пользователя.

        Args:
            call (types.CallbackQuery): The callback query received.
            session (AsyncSession): Async database session.

        Returns:
            None
        """
    await call.answer(cache_time=1)
    admin_filter = IsCallbackAdminCheck(session_pool=session)
    if await admin_filter.check(call):
        # Получаем список пользователей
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
    for user in users_for_page:
        btn_profile = InlineKeyboardButton(text=f'👤 {user.famils} {user.username} ',
                                           callback_data=del_user_callback.new(user_id=user.user_id))
        kb_check_all_users.add(btn_profile)

    # Создание кнопок пагинации
    total_pages = -(-len(users) // USERS_PER_PAGE)  # Округление количества страниц вверх
    page_buttons = generate_page_buttons(page_number, total_pages)
    kb_check_all_users.row(*page_buttons)

    btn_cancel = InlineKeyboardButton(text='⬅ Назад ', callback_data='profile')
    kb_check_all_users.add(btn_cancel)

    await call.message.edit_text('Выберите пользователя для <b>Удаления</b>:', reply_markup=kb_check_all_users)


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
        buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"prev_delete_page_{page_number}"))
    buttons.append(InlineKeyboardButton(text=f'{page_number} / {total_pages}', callback_data='total_user_delete'))
    if page_number < total_pages:
        buttons.append(InlineKeyboardButton(text="▶️ Вперед", callback_data=f"next_delete_page_{page_number}"))
    return buttons


@dp.callback_query_handler(lambda query: query.data.startswith(('prev_delete', 'next_delete')))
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

    if call.data.startswith('prev_delete'):
        page_number -= 1
    else:
        page_number += 1

    users = await select_all_users(session=session)
    await show_users_page(call, users, page_number)


@dp.callback_query_handler(text_contains='delete_user')
async def delete_users(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
        Обработчик удаления пользователя из БД.

        Args:
            call: types.CallbackQuery - The CallbackQuery object triggering the handler.
            session: AsyncSession - The asynchronous session to work with the database.

        Returns:
            None
        """
    await call.answer(cache_time=1)
    callback_data = call.data.split(":")
    user_id = callback_data[1]
    await delete_user(user_id=int(user_id), session=session, commit=True)
    await call.message.answer(f'✅ Вы успешно <b>Удалили</b> пользователя!')

# -------------------------------------КОНЕЦ БЛОКА УДАЛЕНИЯ ПОЛЬЗОВАТЕЛЯ------------------------------------------------
