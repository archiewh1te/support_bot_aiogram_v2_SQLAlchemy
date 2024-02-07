import asyncio
from aiogram import types
from aiogram.dispatcher import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.callback_data import CallbackData
from sqlalchemy.ext.asyncio import AsyncSession

from database.function.user_commands import select_all_users, select_user, update_famils
from state.edit_all_users import edit_famils_user

from loader import dp, bot
from filters import IsCallbackPrivate, IsCallbackAdminCheck

# -------------------------------------БЛОК РЕДАКТИРОВАНИЯ ФАМИЛИИ------------------------------------------------------

# CallbackData для функции редактирования фамилий пользователя
edit_famils_callback = CallbackData("edit_famils", "user_id")

# Определяем количество пользователей на одной странице
USERS_PER_PAGE = 5


@dp.callback_query_handler(IsCallbackPrivate(), text='edit_famils_users')
async def get_edit_famils_users(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
        Обработчик для изменения фамилии пользователя.

        Args:
            call (types.CallbackQuery): The callback query received.
            session (AsyncSession): Async database session.

        Returns:
            None
        """
    await call.answer(cache_time=1)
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
    global msg_users
    start_index = (page_number - 1) * USERS_PER_PAGE
    end_index = start_index + USERS_PER_PAGE
    users_for_page = users[start_index:end_index]

    # Создание клавиатуры страницы
    kb_edit_famils = InlineKeyboardMarkup(row_width=1)
    for user in users_for_page:
        btn_profile = InlineKeyboardButton(text=f'👤 {user.famils} {user.username}',
                                           callback_data=edit_famils_callback.new(user_id=user.user_id))
        kb_edit_famils.add(btn_profile)

    # Создание кнопок пагинации
    total_pages = -(-len(users) // USERS_PER_PAGE)  # Округление количества страниц вверх
    page_buttons = generate_page_buttons(page_number, total_pages)
    kb_edit_famils.row(*page_buttons)

    btn_cancel = InlineKeyboardButton(text='⬅ Назад', callback_data='edit')
    kb_edit_famils.add(btn_cancel)

    msg_users = await call.message.edit_text(f'<b>Выберите пользователя для смены Фамилии:</b> ', reply_markup=kb_edit_famils)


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
        buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"prev_famils_page_{page_number}"))
    buttons.append(InlineKeyboardButton(text=f'{page_number} / {total_pages}', callback_data='total_user_famils'))
    if page_number < total_pages:
        buttons.append(InlineKeyboardButton(text="▶️ Вперед", callback_data=f"next_famils_page_{page_number}"))
    return buttons


@dp.callback_query_handler(lambda query: query.data.startswith(('prev_famils', 'next_famils')))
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

    if call.data.startswith('prev_famils'):
        page_number -= 1
    else:
        page_number += 1

    users = await select_all_users(session=session)
    await show_users_page(call, users, page_number)


@dp.callback_query_handler(text_contains='edit_famils')
async def get_edit_famils(call: types.CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    """
        Обработчик начала изменения фамилии пользователя.

        Args:
            call: types.CallbackQuery - The CallbackQuery object triggering the handler.
            state: FSMContext - The state of the current conversation.
            session: AsyncSession - The asynchronous session to work with the database.

        Returns:
            None
        """
    await call.answer()
    callback_data = call.data.split(":")
    user_id = callback_data[1]
    users = await select_user(user_id=int(user_id), session=session)
    answer = call.message.text
    global edit_famils
    kb_cancel = InlineKeyboardMarkup(row_width=1,
                                     inline_keyboard=[
                                         [
                                             InlineKeyboardButton(text='❌ Отменить', callback_data='quit')
                                         ]
                                     ])
    edit_famils = await dp.bot.send_message(chat_id=call.message.chat.id,
                                            text=f"Введите <b>Фамилию</b> для <b>{users.famils}</b> <b>{users.username}</b> :",
                                            reply_to_message_id=answer, reply_markup=kb_cancel)
    await state.update_data(user_id=user_id, reply_message_from_admin=edit_famils)
    await edit_famils_user.text.set()


@dp.message_handler(state=edit_famils_user.text)
async def get_edit_text(message: types.Message, state: FSMContext, session: AsyncSession) -> None:
    """
            Обработчик сохранения изменений в БД.

            Args:
                message: types.Message - The Message object triggering the handler.
                session: AsyncSession - The asynchronous session to work with the database.

            Returns:
                None
            """
    global msg_edit_famils
    global msg_chat_id, msg_id
    msg_chat_id = message.chat.id
    msg_id = message.message_id
    text = message.text
    data = await state.get_data()
    user_id = data.get('user_id')
    kb_back = InlineKeyboardMarkup(row_width=1)
    btn_back = InlineKeyboardButton(text='⬅ Назад', callback_data='edit_famils_users')
    kb_back.add(btn_back)
    await update_famils(user_id=int(user_id), famils=text, session=session, commit=True)
    users = await select_user(user_id=int(user_id), session=session)
    msg_edit_famils = await message.answer(
        f'✅ Вы успешно сменили <b>Фамилию</b> для пользователя <b>{users.famils}</b> <b>{users.username}</b> на <b>{text}</b>',
        reply_markup=kb_back)
    await state.finish()

    # Удаление сообщений после того как изменили Фамилию пользователю через 1 секунду
    await asyncio.sleep(1)
    await bot.delete_message(msg_chat_id, msg_id)
    await msg_users.delete()
    await edit_famils.delete()


@dp.callback_query_handler(text='quit', state=[edit_famils_user.text])
async def quit_famils_user(call: types.CallbackQuery, state: FSMContext) -> None:
    """
        Обработчик отмены действий.

        Args:
            call: types.CallbackQuery - The CallbackQuery object triggering the handler.
            state: FSMContext - The state of the current conversation.

        Returns:
            None
        """
    await call.answer(cache_time=1)
    await state.finish()
    await call.message.delete()
    await call.message.answer('❌ Отменено')
# -------------------------------------КОНЕЦ БЛОКА РЕДАКТИРОВАНИЯ ФАМИЛИИ ПОЛЬЗОВАТЕЛЯ----------------------------------
