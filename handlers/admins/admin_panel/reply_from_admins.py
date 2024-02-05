import asyncio
from aiogram import types
from aiogram.dispatcher import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.callback_data import CallbackData
from sqlalchemy.ext.asyncio import AsyncSession

from database.function.user_commands import select_all_users, select_user
from state import send_reply_from_admin
from loader import dp, bot
from filters import IsCallbackPrivate, IsCallbackAdminCheck

# ---------------------------------------------БЛОК ПО КНОПКЕ ОТВЕТИТЬ--------------------------------------------------

# CallbackData для функции ответа пользователю
replys_callback = CallbackData("admin_reply", "user_id")

# Определяем количество пользователей на одной странице
USERS_PER_PAGE = 5


@dp.callback_query_handler(IsCallbackPrivate(), text='replysfromadmin')
async def get_reply(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
        Обработчик ответа пользователю по кнопке.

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
    for user in users_for_page:
        btn_profile = InlineKeyboardButton(text=f'👤 {user.famils} {user.username}',
                                           callback_data=replys_callback.new(user_id=user.user_id))
        kb_check_all_users.add(btn_profile)

    # Создание кнопок пагинации
    total_pages = -(-len(users) // USERS_PER_PAGE)  # Округление количества страниц вверх
    page_buttons = generate_page_buttons(page_number, total_pages)
    kb_check_all_users.row(*page_buttons)

    btn_cancel = InlineKeyboardButton(text='⬅ Назад', callback_data='cancel')
    kb_check_all_users.add(btn_cancel)
    await call.message.edit_text('<b>Выберите пользователя чтобы отправить ответ:</b>', reply_markup=kb_check_all_users)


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
        buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"prev_replys_page_{page_number}"))
    buttons.append(InlineKeyboardButton(text=f'{page_number} / {total_pages}', callback_data='total_check'))
    if page_number < total_pages:
        buttons.append(InlineKeyboardButton(text="▶️ Вперед", callback_data=f"next_replys_page_{page_number}"))
    return buttons


@dp.callback_query_handler(lambda query: query.data.startswith(('prev_replys', 'next_replys')))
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

    if call.data.startswith('prev_replys'):
        page_number -= 1
    else:
        page_number += 1

    users = await select_all_users(session=session)
    await show_users_page(call, users, page_number)


@dp.callback_query_handler(text_contains='admin_reply')
async def reply_from_admins(call: types.CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    """
       Обработчик ввода текста для ответа пользователю.

       Args:
           call (types.CallbackQuery): The callback query received.
           state: FSMContext - The state of the current conversation.
           session (AsyncSession): Async database session.

       Returns:
           None
       """
    await call.answer(cache_time=1)
    global reply_message_admin
    callback_data = call.data.split(":")
    user_id = callback_data[1]
    users = await select_user(user_id=int(user_id), session=session)
    answer = call.message.text
    kb_cancel = InlineKeyboardMarkup(row_width=1,
                                     inline_keyboard=[
                                         [
                                             InlineKeyboardButton(text='❌ Отменить', callback_data='quit')
                                         ]
                                     ])
    reply_message_admin = await dp.bot.send_message(chat_id=call.message.chat.id,
                                                    text=f"Введите текст для <b>{users.famils}</b> <b>{users.username}</b> :",
                                                    reply_to_message_id=answer, reply_markup=kb_cancel)
    await state.update_data(user_id=user_id, reply_message_from_admin=reply_message_admin)
    await send_reply_from_admin.text.set()


@dp.message_handler(state=send_reply_from_admin.text)
async def get_reply_text(message: types.Message, state: FSMContext) -> None:
    """
       Обработчик отправки ответа пользователю.

       Args:
           message: types.Message - The Message object triggering the handler.
           state: FSMContext - The state of the current conversation.

       Returns:
           None
       """
    global msg_replys_admin
    global message_chat_replytext
    global message_id_replytext
    text = message.text
    message_chat_replytext = message.chat.id
    message_id_replytext = message.message_id
    data = await state.get_data()
    user_id = data.get('user_id')
    msg_replys_admin = await message.reply('✅ Вы успешно отправили ответ!')
    await dp.bot.send_message(chat_id=user_id,
                              text=f"💬 Новое уведомление!\nСообщение от тех.поддержки:\n\n<b>{text}</b>")
    await state.finish()

    # Удаление сообщений после того как отправили пользователю через 1 секунду
    await asyncio.sleep(1)
    await reply_message_admin.delete()
    await bot.delete_message(message_chat_replytext, message_id_replytext)
    await msg_replys_admin.delete()


@dp.callback_query_handler(text='quit', state=[send_reply_from_admin.text])
async def quit_reply(call: types.CallbackQuery, state: FSMContext) -> None:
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
# ---------------------------------------КОНЕЦ БЛОКА ПО КНОПКЕ ОТВЕТИТЬ-------------------------------------------------
