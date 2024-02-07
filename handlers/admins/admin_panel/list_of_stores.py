from aiogram import types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy.ext.asyncio import AsyncSession

from database.function.shops_commands import select_all_shop
from loader import dp, bot
from filters import IsCallbackPrivate, IsCallbackAdminCheck

# ------------------------------------ БЛОК СПИСКА НАЗВАНИЯ МАГАЗИНОВ --------------------------------------------------

# Определяем количество пользователей на одной странице
STORES_PER_PAGE = 1


@dp.callback_query_handler(IsCallbackPrivate(), text='list_stores')
async def get_edit_menu(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
        Обработчик списка магазина.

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
    shops = sorted(shops, key=lambda x: x.shop_id)  # Сортировка магазинов по имени
    start_index = (page_number - 1) * STORES_PER_PAGE
    end_index = start_index + STORES_PER_PAGE
    shops_for_page = shops[start_index:end_index]

    # Создание клавиатуры страницы
    kb_all_shop = InlineKeyboardMarkup(row_width=1)

    # Создание кнопок пагинации
    total_pages = -(-len(shops) // STORES_PER_PAGE)  # Округление количества страниц вверх
    page_buttons = generate_page_buttons(page_number, total_pages)
    kb_all_shop.row(*page_buttons)

    msg_text = f'<b>📋 Список Магазинов (Организаций):</b>\n'
    msg_text += "\n".join([f'\n🆔 {shop.shop_id}\n\n'
                           f'<b>🏪 Название:</b> {shop.name_shop}\n\n'
                           f'<b>🏪 Описание:</b> {shop.description}' for shop in shops_for_page])

    btn_cancel = InlineKeyboardButton(text='⬅ Назад', callback_data='edit_store')
    kb_all_shop.add(btn_cancel)

    # Обновляем сообщение с помощью edit_message_text()
    await call.message.edit_text(msg_text, reply_markup=kb_all_shop)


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
        buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"prev_number_page_{page_number}"))
    buttons.append(InlineKeyboardButton(text=f'{page_number} / {total_pages}', callback_data='total_stores'))
    if page_number < total_pages:
        buttons.append(InlineKeyboardButton(text="▶️ Вперед", callback_data=f"next_number_page_{page_number}"))
    return buttons


@dp.callback_query_handler(lambda query: query.data.startswith(('prev_number', 'next_number')))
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

    if call.data.startswith('prev_number'):
        page_number -= 1
    else:
        page_number += 1

    shops = await select_all_shop(session=session)
    await show_shops_page(call, shops, page_number)
