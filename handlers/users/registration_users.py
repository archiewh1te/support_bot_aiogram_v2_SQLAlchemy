import asyncio
from aiogram import types
from aiogram.dispatcher import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.callback_data import CallbackData
from sqlalchemy.ext.asyncio import AsyncSession

from data.config import load_config
from database.function.shops_commands import select_all_shop, select_shops
from database.function.user_commands import create_user
from filters import IsMessagePrivate, IsCallbackPrivate
from keyboards.inline.users import kb_regisration_user, kb_cancel_registration_users, kb_start_question
from loader import dp, bot
from state import reg

from utils.misc import rate_limit
import re

config = load_config('.env')  # Load the configuration from .env file


# Хендлер отмены состояния регистрации
@dp.callback_query_handler(IsCallbackPrivate(), text_contains='cancel_registration_users',
                           state=[reg.familiya, reg.name, reg.phone, reg.magazine])
async def quit_registration(call: types.CallbackQuery, state: FSMContext) -> None:
    """
        Эта функция для отмены процесса регистрации пользователя.

        Parameters:
            call (:obj:`types.CallbackQuery`): The callback query object that triggered the handler.
            state (:obj:`FSMContext`): The FSM context that holds the state of the user.

        Returns:
            None
    """
    await call.answer(cache_time=1)
    await call.message.delete()
    await state.finish()
    await call.message.answer('❎ <b>Регистрация отменена</b> ❎\n\n'
                              'Вы отменили регистрацию и можете пройти\n'
                              'повторно нажать кнопку 📝 <b>Регистрация</b>', reply_markup=kb_regisration_user)


# Хендлер регистрации пользователей через инлаин кнопку
@rate_limit(limit=5)
@dp.callback_query_handler(IsCallbackPrivate(), text_contains='registration_users')
async def registration_user(call: types.CallbackQuery) -> None:
    """
        Эта функция для инициации регистрации пользователя.

        Parameters:
            call (:obj:`types.CallbackQuery`): The callback query object that triggered the handler.

        Returns:
            None
    """
    await call.answer(cache_time=1)
    global msg_start_reg
    await call.message.delete()
    msg_start_reg = await call.message.answer('Приветствую тебя! началась регистрация,\nВведите свою <b>Фамилию</b>:\n'
                                              '<b>Например:</b> Иванов', disable_web_page_preview=True,
                                              reply_markup=kb_cancel_registration_users)
    await reg.familiya.set()


# Хендлер регистрации пользователей через команду /reg
@rate_limit(limit=5)
@dp.message_handler(IsMessagePrivate(), commands=['reg'])
async def registration_user_command(message: types.Message) -> None:
    """
        Эта функция обрабатывает команду «/reg» для инициации регистрации пользователя.

        Parameters:
            message (:obj:`types.Message`): The message object that triggered the handler.

        Returns:
            None
    """
    await message.answer('Приветствую тебя! началась регистрация,\nВведите свою <b>Фамилию</b>:\n'
                         '<b>Например:</b> Иванов', disable_web_page_preview=True,
                         reply_markup=kb_cancel_registration_users)
    await reg.familiya.set()


# Хендлер состояния Фамилии
@dp.message_handler(IsMessagePrivate(), state=reg.familiya)
async def familiya_user(message: types.Message, state: FSMContext) -> None:
    """
        Обработчик ввода пользователем своей фамилии во время процесса регистрации.

        Args:
            message (:obj:`types.Message`): The message object that triggered the handler.
            state (:obj:`FSMContext`): The FSM context that holds the state of the user.

        Returns:
            None
    """
    global msg_name
    global message_id_familiya
    global message_chat_familiya
    text_familiya = message.text
    message_chat_familiya = message.chat.id
    message_id_familiya = message.message_id

    await state.update_data(familiya=text_familiya)
    msg_name = await message.answer('Введите своё <b>Имя:</b>\n'
                                    '<b>Например:</b> Иван ')
    await reg.name.set()


# Хендлер состояния Имя
@dp.message_handler(IsMessagePrivate(), state=reg.name)
async def name_user(message: types.Message, state: FSMContext) -> None:
    """
        Обработчик ввода пользователем своего имени во время процесса регистрации.

        Args:
            message (:obj:`types.Message`): The message object that triggered the handler.
            state (:obj:`FSMContext`): The FSM context that holds the state of the user.

        Returns:
            None
    """
    global msg_number
    global message_id_nameuser
    global message_chat_nameuser
    text_name = message.text
    message_chat_nameuser = message.chat.id
    message_id_nameuser = message.message_id

    await state.update_data(name=text_name)
    msg_number = await message.answer(f'Введите свой <b>номер телефона</b> с +7:\n'
                                      f'<b>Например:</b> +7ХХХХХХХХХХ')
    await reg.phone.set()


# Хендлер состояния Номера Телефона
@dp.message_handler(IsMessagePrivate(), state=reg.phone)
async def phone_user(message: types.Message, state: FSMContext, session: AsyncSession) -> None:
    """
        Обработчик ввода пользователем номера телефона во время регистрации.

        Args:
            message (:obj:`types.Message`): The message object that triggered the handler.
            state (:obj:`FSMContext`): The FSM context that holds the state of the user.
            session (:obj:`AsyncSession`): Async session object for database operations.

        Returns:
            None
    """
    global msg_mag
    global message_chat_phoneuser
    global message_id_phoneuser
    answer = message.text
    message_chat_phoneuser = message.chat.id
    message_id_phoneuser = message.message_id
    pattern = r'(^\+7)((\d{10})|(\s\(\d{3}\)\s\d{3}\s\d{2}\s\d{2}))'
    try:
        if re.match(pattern, answer):
            await state.update_data(phone=answer)
            # Клавиатура Магазинов
            kb_all_shop = InlineKeyboardMarkup(row_width=2)
            all_shop = await select_all_shop(session=session)
            for shop in all_shop:
                shops_callback = CallbackData("select_shop", "data_shop")
                btn_profile = InlineKeyboardButton(text=f'🏪 {shop.name_shop}',
                                                   callback_data=shops_callback.new(data_shop=shop.data_shop))

                kb_all_shop.insert(btn_profile)
            btn_cancel_register = InlineKeyboardButton(text='❌ Отмена регистрации ❌',
                                                       callback_data='cancel_registration_users')
            kb_all_shop.row(btn_cancel_register)
            msg_mag = await message.answer('Выберите <b>название</b> своей организации или магазина:\n'
                                           '<b>Например:</b> МояКомпания', reply_markup=kb_all_shop)
            await reg.magazine.set()
        else:
            await message.answer('Введите корректный номер телефона, номер должен начинаться с +7:')
    except:
        await message.answer('Введите корректный номер телефона, номер телефона введен не правильно!')


@dp.callback_query_handler(IsCallbackPrivate(), text_contains="select_shop", state=reg.magazine)
async def magazine_user(call: types.CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    """
        Обработчик выбора магазина в процессе регистрации. И завершения регистрации.

        Args:
            call (:obj:`types.CallbackQuery`): The callback query object that triggered the handler.
            state (:obj:`FSMContext`): The FSM context that holds the state of the user.
            session (:obj:`AsyncSession`): Async session object for database operations.

        Returns:
            None
    """
    await call.answer(cache_time=1)
    global msg_actual
    callback_data = call.data.split(":")
    data_shop = callback_data[1]
    all_shop = await select_shops(data_shop=data_shop, session=session)
    msg_actual = await call.message.answer(f"✅ Вы выбрали <b>{all_shop.name_shop}</b>")
    await state.update_data(magazine=all_shop.name_shop)

    data = await state.get_data()
    familname = data.get('familiya')
    usernames = data.get('name')
    phone = data.get('phone')
    store = data.get('magazine')
    await create_user(user_id=call.from_user.id,
                      tg_first_name=call.from_user.first_name,
                      tg_last_name=call.from_user.last_name,
                      famils=familname.capitalize(),
                      username=usernames.capitalize(),
                      phone=phone,
                      magazin=store,
                      status='active',
                      access=0,
                      reason='no reason', session=session, commit=True)

    await call.message.answer(f'✅ <b>Регистрация успешно завершена!</b>\n\n'
                              f'<b>Ваши данные</b>:\n'
                              f'<b>Фамилия</b>: {familname}\n'
                              f'<b>Имя:</b> {usernames}\n'
                              f'<b>Телефон</b>: {phone}\n'
                              f'<b>Магазин</b>: {store}\n'
                              f'Теперь вы можете задать вопрос\n'
                              f'Нажав кнопку ✉ <b>Задать вопрос</b>\n', reply_markup=kb_start_question)

    await bot.send_message(config.tg_bot.tech_chat_id, f'🆕 <b>У нас новый пользователь</b>\n'
                                                       f'<b>📍NickName</b>: <b><a href="tg://user?id={call.from_user.id}">{call.from_user.first_name}</a></b>\n'
                                                       f'<b>🆔ID:</b> {call.from_user.id}\n'
                                                       f'<b>👤Фамилия</b>: {familname}\n'
                                                       f'<b>👤Имя</b>: {usernames}\n'
                                                       f'<b>📞Телефон</b>: {phone}\n'
                                                       f'<b>🏢Магазин</b>: {store}\n')
    await state.finish()

    # Удаление всех сообщений после завершения регистрации у пользователя через 1 секунду
    await asyncio.sleep(1)
    await msg_start_reg.delete()
    await msg_mag.delete()
    await bot.delete_message(message_chat_familiya, message_id_familiya)
    await bot.delete_message(message_chat_nameuser, message_id_nameuser)
    await bot.delete_message(message_chat_phoneuser, message_id_phoneuser)
    await msg_name.delete()
    await msg_number.delete()
    await msg_actual.delete()
