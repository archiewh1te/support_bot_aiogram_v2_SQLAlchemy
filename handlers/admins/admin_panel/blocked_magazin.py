from aiogram import types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.callback_data import CallbackData
from aiogram.utils.exceptions import ChatNotFound
from sqlalchemy.ext.asyncio import AsyncSession

from data.config import load_config
from database.function.user_commands import select_all_users, update_status_blocked, select_shop
from loader import dp, bot
from filters import IsCallbackAdminCheck, IsCallbackPrivate

config = load_config('.env')  # Load the configuration from .env file

# ----------------------------------------------------БЛОКИРОВКА ОРГАНИЗАЦИИ--------------------------------------------

# CallbackData для функции бана пользователя
block_callback = CallbackData("block_magaz", "user_id")

# Определяем количество пользователей на одной странице
USERS_PER_PAGE = 5


@dp.callback_query_handler(IsCallbackPrivate(), text='blocked_magazin')
async def get_block_magazin(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
    Обработчик для блокировки магазинов.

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
        await show_magazin_page(call, users, page_number)


async def show_magazin_page(call, users, page_number: int) -> None:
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
        btn_profile = InlineKeyboardButton(text=f'🏪 {user.magazin}',
                                           callback_data=block_callback.new(user_id=user.magazin))
        kb_check_all_users.add(btn_profile)

    # Создание кнопок пагинации
    page_buttons = generate_page_buttons(page_number, total_pages)
    kb_check_all_users.row(*page_buttons)

    btn_cancel = InlineKeyboardButton(text='⬅ Назад', callback_data='store')
    kb_check_all_users.add(btn_cancel)

    await call.message.edit_text(f'Выберите <b>Магазин/Организацию</b> для <b>Блокировки</b>:',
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
        buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"prev_magazin_page_{page_number}"))
    buttons.append(InlineKeyboardButton(text=f'{page_number} / {total_pages}', callback_data='total_magaz'))
    if page_number < total_pages:
        buttons.append(InlineKeyboardButton(text="▶️ Вперед", callback_data=f"next_magazin_page_{page_number}"))
    return buttons


@dp.callback_query_handler(lambda query: query.data.startswith(('prev_magazin', 'next_magazin')))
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

    if call.data.startswith('prev_magazin'):
        page_number -= 1
    else:
        page_number += 1

    users = await select_all_users(session=session)
    await show_magazin_page(call, users, page_number)


@dp.callback_query_handler(text_contains='block_magaz')
async def unban_user(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
    Обработчик ввода причины бана пользователя и изменения статуса в БД.

    Args:
        call: types.CallbackQuery - The CallbackQuery object triggering the handler.
        session: AsyncSession - The asynchronous session to work with the database.

    Returns:
        None
    """
    await call.answer(cache_time=1)
    callback_data = call.data.split(":")
    user_magazin = callback_data[1]
    all_shop = await select_shop(magazin=user_magazin, session=session)
    for user in all_shop:
        await update_status_blocked(user_id=user.user_id, status='banned',
                                    reason='blocking', session=session, commit=True)
        try:
            await bot.send_message(chat_id=user.user_id,
                                   text='❗️❗️❗️ <b>ВНИМАНИЕ</b> ❗️❗️❗️\n\n'
                                        '🔐 Обслуживание <b>приостановлено</b>, обратитесь к руководству.')
        except ChatNotFound:
            await call.message.answer(f'✅ Вы успешно <b>Заблокировали</b> организацию <b>{user_magazin}</b> !')
            continue
        except Exception as e:
            await call.message.answer(
                f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await dp.bot.send_message(config.tg_bot.dev_id,
                                      f"Случилась <b>ошибка</b> в чате <b>{call.message.from_user.id}</b>\nСтатус "
                                      f"ошибки: <code>{e}</code>")
    await call.message.answer(
        f'✅ Вы успешно <b>Заблокировали</b> организацию <b>{user_magazin}</b> !')
