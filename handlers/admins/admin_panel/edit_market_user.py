import asyncio
from aiogram import types
from aiogram.dispatcher import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.callback_data import CallbackData
from sqlalchemy.ext.asyncio import AsyncSession

from database.function.user_commands import select_all_users, select_user, update_shop
from state.edit_all_users import edit_market_user

from loader import dp, bot
from filters import IsCallbackPrivate, IsCallbackAdminCheck

# -------------------------------------БЛОК РЕДАКТИРОВАНИЯ МАГАЗИНА ПОЛЬЗОВАТЕЛЯ----------------------------------------

# CallbackData для функции изменения магазина или организации пользователя
editmarket_callback = CallbackData("edit_market", "user_id")

# Определяем количество пользователей на одной странице
USERS_PER_PAGE = 5


@dp.callback_query_handler(IsCallbackPrivate(), text='edit_market_users')
async def get_edit_market_users(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
            Обработчик для изменения магазина пользователя.

            Args:
                call (types.CallbackQuery): The callback query received.
                session (AsyncSession): Async database session.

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
    for user in users_for_page:
        btn_profile = InlineKeyboardButton(text=f'👤 {user.famils} {user.username} ',
                                           callback_data=editmarket_callback.new(user_id=user.user_id))
        kb_check_all_users.add(btn_profile)

    # Создание кнопок пагинации
    total_pages = -(-len(users) // USERS_PER_PAGE)  # Округление количества страниц вверх
    page_buttons = generate_page_buttons(page_number, total_pages)
    kb_check_all_users.row(*page_buttons)

    btn_cancel = InlineKeyboardButton(text='⬅ Назад', callback_data='edit')
    kb_check_all_users.add(btn_cancel)
    await call.message.edit_text('<b>Выберите пользователя чтобы сменить магазин:</b>',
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
        buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"prev_market_page_{page_number}"))
    buttons.append(InlineKeyboardButton(text=f'{page_number} / {total_pages}', callback_data='total_market'))
    if page_number < total_pages:
        buttons.append(InlineKeyboardButton(text="▶️ Вперед", callback_data=f"next_market_page_{page_number}"))
    return buttons


@dp.callback_query_handler(lambda query: query.data.startswith(('prev_market', 'next_market')))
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

    if call.data.startswith('prev_market'):
        page_number -= 1
    else:
        page_number += 1

    users = await select_all_users(session=session)
    await show_users_page(call, users, page_number)


@dp.callback_query_handler(text_contains='edit_market')
async def edit_market(call: types.CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    """
            Обработчик начала изменения магазина пользователя.

            Args:
                call: types.CallbackQuery - The CallbackQuery object triggering the handler.
                state: FSMContext - The state of the current conversation.
                session: AsyncSession - The asynchronous session to work with the database.

            Returns:
                None
            """
    await call.answer(cache_time=1)
    callback_data = call.data.split(":")
    print(callback_data)
    user_id = callback_data[1]
    users = await select_user(user_id=int(user_id), session=session)
    answer = call.message.text
    global edit_market
    kb_cancel = InlineKeyboardMarkup(row_width=1,
                                     inline_keyboard=[
                                         [
                                             InlineKeyboardButton(text='❌ Отменить', callback_data='quit')
                                         ]
                                     ])
    edit_market = await dp.bot.send_message(chat_id=call.message.chat.id,
                                            text=f"Введите <b>Магазин/Организацию</b> для <b>{users.famils}</b> <b>{users.username}</b> :",
                                            reply_to_message_id=answer, reply_markup=kb_cancel)
    await state.update_data(user_id=user_id, reply_message_from_admin=edit_market)
    await edit_market_user.text.set()


@dp.message_handler(state=edit_market_user.text)
async def get_edit_text(message: types.Message, state: FSMContext, session: AsyncSession) -> None:
    """
            Обработчик сохранения изменений в БД.

            Args:
                message: types.Message - The Message object triggering the handler.
                state: FSMContext - The state of the current conversation.
                session: AsyncSession - The asynchronous session to work with the database.

            Returns:
                None
            """
    global msg_chat_market, msg_id_market
    msg_chat_market = message.chat.id
    msg_id_market = message.message_id
    text = message.text
    data = await state.get_data()
    user_id = data.get('user_id')
    await update_shop(user_id=int(user_id), magazin=text, session=session, commit=True)
    users = await select_user(user_id=int(user_id), session=session)
    await message.answer(
        f'✅ Вы успешно сменили <b>Магазин/Организацию</b> для пользователя <b>{users.famils}</b> <b>{users.username}</b> на <b>{text}</b>')
    await state.finish()

    # Удаление сообщений после того как изменили Имя пользователю через 1 секунду
    await asyncio.sleep(1)
    await bot.delete_message(msg_chat_market, msg_id_market)
    await edit_market.delete()


@dp.callback_query_handler(text='quit', state=[edit_market_user.text])
async def quit_market_user(call: types.CallbackQuery, state: FSMContext) -> None:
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
# -------------------------------------КОНЕЦ БЛОКА РЕДАКТИРОВАНИЯ МАГАЗИНА----------------------------------------------
