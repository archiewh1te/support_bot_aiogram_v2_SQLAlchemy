import asyncio

from aiogram import types
from aiogram.dispatcher import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from database.function.shops_commands import create_shops, count_shops
from state import Shops_add
from loader import dp, bot
from filters import IsCallbackAdminCheck, IsCallbackPrivate


# --------------------------------- БЛОК ДОБАВЛЕНИЯ МАГАЗИНА В БД ------------------------------------------------------


@dp.callback_query_handler(IsCallbackPrivate(), text='create_store')
async def add_store(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
    Обработчик добавления нового магазина.

    Args:
        call: types.CallbackQuery - The CallbackQuery object triggering the handler.
        session: AsyncSession - The asynchronous session to work with the database.

    Returns:
        None
    """
    await call.answer(cache_time=1)
    global msg_name
    admin_filter = IsCallbackAdminCheck(session_pool=session)
    if await admin_filter.check(call):
        msg_name = await call.message.answer('Введите <b>название</b> магазина:\n')
        await Shops_add.name.set()


@dp.message_handler(state=Shops_add.name)
async def name_store(message: types.Message, state: FSMContext) -> None:
    """
    Обработчик ввода названия магазина.

    Args:
        message: types.Message - The Message object triggering the handler.
        state: FSMContext - The state of the current conversation.

    Returns:
        None
    """
    global msg_prefix
    text_name = message.text
    await state.update_data(name=text_name)
    msg_prefix = await message.answer('Введите <b>префикс</b> для магазина: ')
    await Shops_add.prefix.set()


@dp.message_handler(state=Shops_add.prefix)
async def name_store(message: types.Message, state: FSMContext) -> None:
    """
    Обработчик ввода префикса магазина.

    Args:
        message: types.Message - The Message object triggering the handler.
        state: FSMContext - The state of the current conversation.

    Returns:
        None
    """
    global msg_desc
    text_prefix = message.text
    await state.update_data(prefix=text_prefix)
    msg_desc = await message.answer('Введите <b>описание</b> магазина: ')
    await Shops_add.description.set()


@dp.message_handler(state=Shops_add.description)
async def description_store(message: types.Message, state: FSMContext, session: AsyncSession) -> None:
    """
    Обработчик ввода описания магазина.

    Args:
        message: types.Message - The Message object triggering the handler.
        state: FSMContext - The state of the current conversation.
        session: AsyncSession - The asynchronous session to work with the database.

    Returns:
        None
    """
    text_description = message.text
    await state.update_data(description=text_description)
    data = await state.get_data()
    name_shop = data.get('name')
    prefix_shop = data.get('prefix')
    description_shop = data.get('description')
    await create_shops(session=session, shop_id=await count_shops(session=session) + 1, name_shop=name_shop,
                       data_shop=prefix_shop,
                       description=description_shop, commit=True)
    await message.answer(f'✅ Вы успешно <b>Добавили</b> организацию <b>{name_shop}</b> !')
    await state.finish()

    # Удаление сообщений после того как изменили Фамилию пользователю через 1 секунду
    await asyncio.sleep(1)
    await msg_name.delete()
    await msg_prefix.delete()
    await msg_desc.delete()
