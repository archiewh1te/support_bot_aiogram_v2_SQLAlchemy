import asyncio
from aiogram import types
from aiogram.dispatcher import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.callback_data import CallbackData
from sqlalchemy.ext.asyncio import AsyncSession

from database.function.shops_commands import select_all_shop, select_shops_id, update_desc_shop
from loader import dp, bot
from filters import IsCallbackPrivate, IsCallbackAdminCheck
from state import edit_desc_shop

# ------------------------------------ БЛОК РЕДАКТИРОВАНИЯ ОПИСАНИЯ МАГАЗИНА -------------------------------------------

# CallbackData для функции редактирования фамилий пользователя
edit_shop_prefix = CallbackData("shop_desc", "shop_id")

# Определяем количество пользователей на одной странице
SHOPS_PAGE_LIMIT = 5


@dp.callback_query_handler(IsCallbackPrivate(), text='edit_shop_desc')
async def get_edit_desc(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
            Обработчик для изменения описания магазина.

            Args:
                call (types.CallbackQuery): The callback query received.
                session (AsyncSession): Async database session.

            Returns:
                None
            """
    await call.answer(cache_time=1)
    admin_filter = IsCallbackAdminCheck(session_pool=session)
    if await admin_filter.check(call):
        shops = await select_all_shop(session=session)
        page_number = 1  # изначально отображаем первую страницу пользователей
        await show_shops_page(call, shops, page_number)


async def show_shops_page(call, shops, page_number) -> None:
    """
            Отображение списка магазинов на странице с заданным номером.

            Args:
                call: types.CallbackQuery - The CallbackQuery object triggering the handler.
                shops: List - The list of shops to be displayed.
                page_number: int - The number of the page to be displayed.

            Returns:
                 None
            """
    global msg_users
    start_index = (page_number - 1) * SHOPS_PAGE_LIMIT
    end_index = start_index + SHOPS_PAGE_LIMIT
    shops_for_page = shops[start_index:end_index]

    # Создание клавиатуры страницы
    kb_all_shop = InlineKeyboardMarkup(row_width=1)
    for shop in shops_for_page:
        btn_profile = InlineKeyboardButton(text=f'🏪 {shop.name_shop}',
                                           callback_data=edit_shop_prefix.new(shop_id=shop.shop_id))
        kb_all_shop.add(btn_profile)

    # Создание кнопок пагинации
    total_pages = -(-len(shops) // SHOPS_PAGE_LIMIT)  # Округление количества страниц вверх
    page_buttons = generate_page_buttons(page_number, total_pages)
    kb_all_shop.row(*page_buttons)

    btn_cancel = InlineKeyboardButton(text='⬅ Назад', callback_data='edit_store')
    kb_all_shop.add(btn_cancel)

    msg_users = await call.message.edit_text(f'<b>Выберите Магазин(Организацию):</b> ', reply_markup=kb_all_shop)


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
        buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"prev_shop_desc_page_{page_number}"))
    buttons.append(InlineKeyboardButton(text=f'{page_number} / {total_pages}', callback_data='total_shops_name'))
    if page_number < total_pages:
        buttons.append(InlineKeyboardButton(text="▶️ Вперед", callback_data=f"next_shop_desc_page_{page_number}"))
    return buttons


@dp.callback_query_handler(lambda query: query.data.startswith(('prev_shop_desc', 'next_shop_desc')))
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

    if call.data.startswith('prev_shop_prefix'):
        page_number -= 1
    else:
        page_number += 1

    shops = await select_all_shop(session=session)
    await show_shops_page(call, shops, page_number)


@dp.callback_query_handler(text_contains='shop_desc')
async def start_text_desc(call: types.CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    """
            Обработчик начала изменения описания магазина.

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
    shop_id = callback_data[1]
    shops = await select_shops_id(shop_id=int(shop_id), session=session)
    answer = call.message.text
    global msg_name
    kb_cancel = InlineKeyboardMarkup(row_width=1,
                                     inline_keyboard=[
                                         [
                                             InlineKeyboardButton(text='❌ Отменить', callback_data='quit')
                                         ]
                                     ])
    msg_name = await dp.bot.send_message(chat_id=call.message.chat.id,
                                         text=f"Введите <b>Описание</b> для <b>{shops.name_shop}</b>:",
                                         reply_to_message_id=answer, reply_markup=kb_cancel)
    await state.update_data(shop_id=shop_id)
    await edit_desc_shop.text.set()


@dp.message_handler(state=edit_desc_shop.text)
async def text_edit_desc(message: types.Message, state: FSMContext, session: AsyncSession) -> None:
    """
            Обработчик сохранения изменений в БД.

            Args:
                message: types.Message - The Message object triggering the handler.
                state: FSMContext - The state of the current conversation.
                session: AsyncSession - The asynchronous session to work with the database.

            Returns:
                None
            """
    global msg_edit_name
    global msg_chat_id, msg_id
    msg_chat_id = message.chat.id
    msg_id = message.message_id
    text = message.text
    data = await state.get_data()
    shop_id = data.get('shop_id')
    await update_desc_shop(shop_id=int(shop_id), description=text, session=session, commit=True)
    shops = await select_shops_id(shop_id=int(shop_id), session=session)
    msg_edit_name = await message.answer(
        f'✅ Вы успешно сменили <b>Описание</b> магазина(организации) <b>{shops.name_shop}</b> на <b>{text}</b>')
    await state.finish()

    # Удаление сообщений после того как изменили Фамилию пользователю через 1 секунду
    await asyncio.sleep(1)
    await bot.delete_message(msg_chat_id, msg_id)
    await msg_name.delete()


@dp.callback_query_handler(text='quit', state=[edit_desc_shop.text])
async def quit_shop_desc(call: types.CallbackQuery, state: FSMContext) -> None:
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
