import asyncio
from aiogram import types
from aiogram.dispatcher import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.callback_data import CallbackData
from sqlalchemy.ext.asyncio import AsyncSession
from database.function.user_commands import select_all_users, update_status_reason, select_user
from state.banned_users import to_banned_user
from loader import dp, bot
from filters import IsCallbackAdminCheck, IsCallbackPrivate

# ---------------------------------------БЛОК БАНА ПОЛЬЗОВАТЕЛЯ---------------------------------------------------------

# CallbackData для функции бана пользователя
ban_user_callback = CallbackData("ban_user", "user_id")

# Определяем количество пользователей на одной странице
USERS_PER_PAGE = 5


@dp.callback_query_handler(IsCallbackPrivate(), text='banned_users')
async def get_banned_user(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
    Обработчик бана пользователей.

    Args:
        call: types.CallbackQuery - The CallbackQuery object triggering the handler.
        session: AsyncSession - The asynchronous session to work with the database.

    Returns:
        None
    """
    await call.answer(cache_time=1)
    admin_filter = IsCallbackAdminCheck(session_pool=session)
    if await admin_filter.check(call):
        users = await select_all_users(session=session)
        page_number = 1  # изначально отображаем первую страницу пользователей
        await show_users_page(call, users, page_number)


async def show_users_page(call, users: list, page_number: int) -> None:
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
    total_pages = -(-len(users) // USERS_PER_PAGE)  # Округление количества страниц вверх
    end_index = start_index + USERS_PER_PAGE
    users_for_page = users[start_index:end_index]

    # Создание клавиатуры страницы
    kb_check_all_users = InlineKeyboardMarkup(row_width=1)
    for user in users_for_page:
        btn_profile = InlineKeyboardButton(text=f'👤{user.famils} {user.username}',
                                           callback_data=ban_user_callback.new(user_id=user.user_id))
        kb_check_all_users.add(btn_profile)

    # Создание кнопок пагинации
    page_buttons = generate_page_buttons(page_number, total_pages)
    kb_check_all_users.row(*page_buttons)

    btn_cancel = InlineKeyboardButton(text='⬅ Назад', callback_data='profile')
    kb_check_all_users.add(btn_cancel)

    await call.message.edit_text(f'Выберите пользователя для <b>Бана</b>:',
                                 reply_markup=kb_check_all_users)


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
        buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"prev_page_{page_number}"))
    buttons.append(InlineKeyboardButton(text=f'{page_number} / {total_pages}', callback_data='total_banlist'))
    if page_number < total_pages:
        buttons.append(InlineKeyboardButton(text="▶️ Вперед", callback_data=f"next_page_{page_number}"))
    return buttons


@dp.callback_query_handler(lambda query: query.data.startswith(('prev_page', 'next_page')))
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

    if call.data.startswith('prev_page'):
        page_number -= 1
    else:
        page_number += 1

    users = await select_all_users(session=session)
    await show_users_page(call, users, page_number)


@dp.callback_query_handler(text_contains='ban_user')
async def ban_user(call: types.CallbackQuery, state: FSMContext) -> None:
    """
    Обработчик действий пользователя по бану.

    Args:
        call: types.CallbackQuery - The CallbackQuery object triggering the handler.
        state: FSMContext - The state of the current conversation.

    Returns:
        None
    """
    await call.answer()
    callback_data = call.data.split(":")
    user_id = callback_data[1]
    answer = call.message.text
    global reason_banned
    reason_banned = await dp.bot.send_message(chat_id=call.message.chat.id,
                                              text=f"Введите <b>причину</b> для <b>бана</b>:",
                                              reply_to_message_id=answer)
    await state.update_data(user_id=user_id, reply_message_from_admin=reason_banned)
    await to_banned_user.text.set()


@dp.message_handler(state=to_banned_user.text)
async def reason_text(message: types.Message, state: FSMContext, session: AsyncSession) -> None:
    """
    Обработчик ввода причины бана пользователя и изменения статуса в БД.

    Args:
        message: types.Message - The Message object triggering the handler.
        state: FSMContext - The state of the current conversation.
        session: AsyncSession - The asynchronous session to work with the database.

    Returns:
        None
    """
    msg_chat_banned = message.chat.id
    msg_id_banned = message.message_id
    reason = message.text
    data = await state.get_data()
    user_id = data.get('user_id')
    await update_status_reason(user_id=int(user_id), status='banned', reason=reason, session=session, commit=True)
    users = await select_user(user_id=int(user_id), session=session)
    await state.finish()
    await message.answer(
        f'✅ Вы успешно <b>забанили</b> пользователя <b>{users.famils}</b> <b>{users.username}</b>\n🚫Причина: <code>{reason}</code>')
    await bot.send_message(chat_id=user_id,
                           text=f"⚠️Администратор <b>заблокировал</b> Вас \nПричина: <code>{reason}</code>")

    # Удаление сообщений после того как изменили Имя пользователю через 1 секунду
    await asyncio.sleep(1)
    await bot.delete_message(msg_chat_banned, msg_id_banned)
    await reason_banned.delete()

# -----------------------------------------КОНЕЦ БЛОКА БАНА ПОЛЬЗОВАТЕЛЯ------------------------------------------------
