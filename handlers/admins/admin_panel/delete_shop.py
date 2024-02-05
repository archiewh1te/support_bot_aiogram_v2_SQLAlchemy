from aiogram import types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.callback_data import CallbackData
from sqlalchemy.ext.asyncio import AsyncSession

from database.function.shops_commands import select_all_shop, delete_shop
from filters import IsCallbackPrivate, IsCallbackAdminCheck
from loader import dp

# ---------------------------- БЛОК УДАЛЕНИЯ МАГАЗИНА В БД -------------------------------------------------------------

# CallbackData для функции удаления магазина из БД
del_shop_callback = CallbackData("delete_shops", "shop_id")

# Определяем количество пользователей на одной странице
SHOPS_PER_PAGE = 5


@dp.callback_query_handler(IsCallbackPrivate(), text='delete_store')
async def get_del_shop(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
        Обработчик для просмотра магазина.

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
        shops = await select_all_shop(session=session)
        page_number = 1  # изначально отображаем первую страницу пользователей
        await show_shop_page(call, shops, page_number)


async def show_shop_page(call, shops, page_number) -> None:
    """
        Отображение списка пользователей на странице с заданным номером.

        Args:
            call: types.CallbackQuery - The CallbackQuery object triggering the handler.
            shops: List - The list of shops to be displayed.
            page_number: int - The number of the page to be displayed.

        Returns:
             None
        """
    start_index = (page_number - 1) * SHOPS_PER_PAGE
    end_index = start_index + SHOPS_PER_PAGE
    shop_for_page = shops[start_index:end_index]

    # Создание клавиатуры страницы
    kb_all_shops = InlineKeyboardMarkup(row_width=1)
    for shop in shop_for_page:
        btn_profile = InlineKeyboardButton(text=f'🏪 {shop.name_shop}',
                                           callback_data=del_shop_callback.new(shop_id=shop.shop_id))
        kb_all_shops.add(btn_profile)

    # Создание кнопок пагинации
    total_pages = -(-len(shops) // SHOPS_PER_PAGE)  # Округление количества страниц вверх
    page_buttons = generate_page_buttons(page_number, total_pages)
    kb_all_shops.row(*page_buttons)

    btn_cancel = InlineKeyboardButton(text='⬅ Назад', callback_data='store')
    kb_all_shops.add(btn_cancel)

    await call.message.edit_text('Выберите <b>магазин</b> для <b>Удаления</b>:', reply_markup=kb_all_shops)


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
        buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"prev_shops_page_{page_number}"))
    buttons.append(InlineKeyboardButton(text=f'{page_number} / {total_pages}', callback_data='total_shops_delete'))
    if page_number < total_pages:
        buttons.append(InlineKeyboardButton(text="▶️ Вперед", callback_data=f"next_shops_page_{page_number}"))
    return buttons


@dp.callback_query_handler(lambda query: query.data.startswith(('prev_shops', 'next_shops')))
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

    if call.data.startswith('prev_shops'):
        page_number -= 1
    else:
        page_number += 1

    shops = await select_all_shop(session=session)
    await show_shop_page(call, shops, page_number)


@dp.callback_query_handler(text_contains='delete_shops')
async def delete_shops(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
        Обработчик для удаления магазина из БД.

        Args:
            call: types.CallbackQuery - The CallbackQuery object triggering the handler.
            session: AsyncSession - The asynchronous session to work with the database.

        Returns:
            None
        """
    await call.answer(cache_time=1)
    callback_data = call.data.split(":")
    shop_id = callback_data[1]
    await delete_shop(shop_id=int(shop_id), session=session, commit=True)
    await call.message.answer(f'✅ Вы успешно <b>Удалили</b> магазин!')

# -------------------------------------КОНЕЦ БЛОКА УДАЛЕНИЯ ПОЛЬЗОВАТЕЛЯ------------------------------------------------
