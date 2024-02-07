import asyncio
import time
import aiofiles
from aiogram import types
from aiogram.dispatcher import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from data.config import load_config
from database.function.admin_commands import select_admin
from database.function.applications_commands import (add_app, count_applications, update_reply_applications,
                                                     update_status_applications)
from database.function.user_commands import select_user
from filters import IsCallbackPrivate, IsMessagePrivate, IsCallbackUserCheck
from keyboards.inline.users import kb_regisration_user, kb_menu_applications, kb_close_the_app
from keyboards.inline.users.start_question import kb_cancel_all, kb_start_question
from state import send_app_from_user, answer_from_admins
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.callback_data import CallbackData
from asyncio import sleep
from loader import dp, bot

config = load_config('.env')  # Load the configuration from .env file

date_now = time.strftime("%Y-%m-%d", time.localtime())
time_now = time.strftime("%H:%M:%S", time.localtime())


@dp.callback_query_handler(IsCallbackPrivate(), text_contains='start_question')
async def send_answer(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
        Обработка нажатия кнопки "Задать вопрос" и запуск процесса отправки заявки
    """
    await call.answer(cache_time=1)
    await call.message.delete()
    global msg_answer
    try:
        user_filter = IsCallbackUserCheck(session_pool=session)
        if await user_filter.check(call):
            kb_cancel_app = InlineKeyboardMarkup(row_width=1,
                                                 inline_keyboard=[
                                                     [
                                                         InlineKeyboardButton(text='❌ Отмена подачи заявки ❌',
                                                                              callback_data='quit')
                                                     ]
                                                 ])
            msg_answer = await call.message.answer(
                f"📝 Здравствуйте, формат заявки: Вы указываете магазин и номер кассы, "
                f"ваша проблема с которой вы столкнулись (Можно и нужно прикрепить фото):", reply_markup=kb_cancel_app)

            await send_app_from_user.text.set()
    except Exception:
        await call.message.answer(
            f'Приветствую тебя @<a href="tg://user?id={call.from_user.id}">{call.from_user.first_name}</a>!\n'
            f'Вы попали в <b>тех.поддержку</b> 🛠\n'
            f'Для продолжения вам нужно <b>зарегистрироваться</b>, '
            'нажмите кнопку 📝<b>Регистрация</b> или воспользуйтесь командой <b>/reg</b>',
            reply_markup=kb_regisration_user)


@dp.message_handler(IsMessagePrivate(), state=send_app_from_user)
async def notice_text(message: types.Message, state: FSMContext, session: AsyncSession) -> None:
    """
        Обработка текстового сообщения от пользователя для заявки
    """
    await message.delete()
    answer = message.text
    await state.update_data(text=answer)
    await message.answer(text=f'<b>Вы написали</b>: {answer}', reply_markup=kb_menu_applications)
    await send_app_from_user.state.set()
    await asyncio.sleep(3)
    await msg_answer.delete()

    # СОХРАНЕНИЕ СООБЩЕНИЙ В ЛОГИ ТО ЧТО ПИШУТ БОТУ
    users = await select_user(user_id=message.from_user.id, session=session)
    async with aiofiles.open(file='logs/chat_logs.log', mode='a+', encoding='utf-8') as file:
        await file.write(
            f'Дата: {message.date} Фамилия: {users.famils} Имя: {users.username} UserId: {message.from_user.id} '
            f'Сообщение: {message.text}\n')


@dp.callback_query_handler(text='next', state=send_app_from_user.state)
async def start_notice(call: types.CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    """
        Обработка нажатия кнопки 'Далее' для отправки формы заявки с текстом
    """
    await call.answer(cache_time=1)
    await call.message.delete()
    markupdelete = types.ReplyKeyboardRemove()
    data = await state.get_data()
    text = data.get('text')
    await state.finish()

    # Запись в БД заявки от пользователя
    users = await select_user(user_id=call.from_user.id, session=session)
    # Получаем все айди и прибавляем на +1
    app_id_count = await count_applications(session=session) + 1
    create_app = await add_app(app_id=app_id_count,
                               status='🚫 Заявка открыта!',
                               user_id=call.from_user.id,
                               tg_first_name=call.from_user.first_name,
                               tg_last_name=call.from_user.last_name,
                               famils=users.famils,
                               username=users.username,
                               phone=users.phone,
                               magazin=users.magazin,
                               text_app=text,
                               reply_text_admin='NULL',
                               by_admin=0, time_create_app=f'{date_now} - {time_now}', session=session, commit=True)

    # Кнопка Ответить от сотрудника технической поддержки когда присылают текст
    news_callback = CallbackData("reply_answer", "user_id", "app_id")
    keyboard = InlineKeyboardMarkup(row_width=1)
    btn_reply = InlineKeyboardButton(text='💬 Ответить',
                                     callback_data=news_callback.new(user_id=call.message.chat.id, app_id=app_id_count))
    keyboard.add(btn_reply)
    try:
        await dp.bot.send_message(config.tg_bot.tech_chat_id, text=f"✉ | Новый вопрос\n\n"
                                                                   f"<b>#️⃣ Номер заявки: {app_id_count}</b>\n"
                                                                   f"📅 <b>Дата:</b> <code>{create_app.time_create_app}</code>\n"
                                                                   f"<b>❗ Статус заявки:</b> {create_app.status} \n"
                                                                   f'<b>👤 От: <a href="tg://user?id={call.from_user.id}">{call.from_user.first_name}</a></b>\n'
                                                                   f"<b>🆔 ID:</b> <code>{call.from_user.id}</code>\n"
                                                                   f"<b>👤 Фамилия:</b> {users.famils} \n"
                                                                   f"<b>👤 Имя:</b> {users.username} \n"
                                                                   f"<b>📞 Номер телефона:</b> {users.phone}  \n"
                                                                   f"<b>🏢 Организация:</b> {users.magazin} \n"
                                                                   f"<b>⁉ Вопрос:</b> <code>{text}</code>\n\n📝 Чтобы "
                                                                   f"ответить на"
                                                                   f"вопрос нажмите кнопку <b>💬Ответить</b>",
                                  reply_markup=keyboard)
        await sleep(0.33)
    except Exception as e:
        await call.message.answer(
            f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
        await dp.bot.send_message(config.tg_bot.dev_id,
                                  f"Случилась <b>ошибка</b> в чате <b>{call.message.chat.id}</b>\nСтатус ошибки: <code>{e}</code>")
    await call.message.answer('✉ Ваш вопрос был отослан! Ожидайте ответа от тех.поддержки.',
                              reply_markup=markupdelete)


@dp.callback_query_handler(text='add_photo', state=send_app_from_user.state)
async def add_photo(call: types.CallbackQuery) -> None:
    """
        Обработка нажатия кнопки 'Добавить фото' для заявки
    """
    await call.message.delete()
    global msg_photo_answer
    msg_photo_answer = await call.message.answer('<b>Пришлите фото</b>:', reply_markup=kb_cancel_all)
    await send_app_from_user.photo.set()


@dp.message_handler(IsMessagePrivate(), state=send_app_from_user.photo, content_types=types.ContentType.PHOTO)
async def send_text(message: types.Message, state: FSMContext) -> None:
    """
        Обработка отправки сообщения с фотографией и встроенной клавиатурой.

        Args:
            message (Message): The message received.
            state (FSMContext): State of the conversation.

        Returns:
            None
    """
    await msg_photo_answer.delete()
    await message.delete()
    photo_file_id = message.photo[-1].file_id
    await state.update_data(photo=photo_file_id)
    data = await state.get_data()
    text = data.get('text')
    photo = data.get('photo')
    kb_send_photo = InlineKeyboardMarkup(row_width=2,
                                         inline_keyboard=[
                                             [
                                                 InlineKeyboardButton(text='⬆️ Отправить', callback_data='next'),
                                                 InlineKeyboardButton(text='❌ Отменить', callback_data='quit')
                                             ]
                                         ])
    await message.answer_photo(photo=photo, caption=f'<b>Вы написали</b>: {text}\n'
                                                    f'И прикрепили фото, теперь нажмите кнопку ⬆Отправить',
                               reply_markup=kb_send_photo)


# Отправка сообщений в группу ТП с фото
@dp.callback_query_handler(text='next', state=send_app_from_user.photo)
async def get_start_notice(call: types.CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    """
        Обработка запроса когда пользователь нажимает кнопку «Далее» после отправки фотографии.

        Args:
            call (CallbackQuery): The callback query received.
            state (FSMContext): State of the conversation.
            session (AsyncSession): Async database session.

        Returns:
            None
    """
    await call.message.delete()
    await call.answer(cache_time=1)
    markupdelete = types.ReplyKeyboardRemove()
    data = await state.get_data()
    text = data.get('text')
    photo = data.get('photo')
    await state.finish()

    # ----------------------------------БЛОК ОТВЕТА ПОЛЬЗОВАТЕЛЮ----------------------------------------------------
    # Запись в БД заявки от пользователя

    users = await select_user(user_id=call.from_user.id, session=session)
    app_id_count = await count_applications(session=session) + 1
    create_app = await add_app(app_id=app_id_count,
                               status='🚫 Заявка открыта!',
                               user_id=call.from_user.id,
                               tg_first_name=call.from_user.first_name,
                               tg_last_name=call.from_user.last_name,
                               famils=users.famils,
                               username=users.username,
                               phone=users.phone,
                               magazin=users.magazin,
                               text_app=text,
                               reply_text_admin='NULL',
                               by_admin=0, time_create_app=f'{date_now} - {time_now}', session=session, commit=True)

    # Кнопка Ответить от сотрудника технической поддержки когда присылают фото
    news_callback = CallbackData("reply_answer", "user_id", "app_id")
    keyboard = InlineKeyboardMarkup(row_width=1)
    menu_1 = InlineKeyboardButton(text='💬 Ответить',
                                  callback_data=news_callback.new(user_id=call.message.chat.id, app_id=app_id_count))
    keyboard.add(menu_1)

    # Отправка заявки с фото в группу ТП
    try:
        await dp.bot.send_photo(config.tg_bot.tech_chat_id,
                                photo=photo,
                                caption=f"✉ | Новый вопрос\n\n"
                                        f"<b>#️⃣ Номер заявки: {app_id_count}</b>\n"
                                        f"📅 <b>Дата:</b> <code>{create_app.time_create_app}</code>\n"
                                        f"<b>❗ Статус заявки:</b> {create_app.status}\n"
                                        f'<b>👤 От: <a href="tg://user?id={call.from_user.id}">{call.from_user.first_name}</a></b>\n'
                                        f'<b>🆔 ID:</b> <code>{call.from_user.id}</code>\n'
                                        f"<b>👤 Фамилия:</b> {users.famils} \n"
                                        f"<b>👤 Имя:</b> {users.username} \n"
                                        f"<b>📞 Номер телефона:</b> {users.phone}  \n"
                                        f"<b>🏢 Организация:</b> {users.magazin} \n"
                                        f"<b>⁉ Вопрос:</b> <code>{text}</code>\n\n📝 Чтобы "
                                        f"ответить на вопрос нажмите кнопку <b>💬Ответить</b>",
                                reply_markup=keyboard)
        await sleep(0.33)
    except Exception as e:
        await call.message.answer(
            f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
        await dp.bot.send_message(config.tg_bot.dev_id,
                                  f"Случилась <b>ошибка</b> в чате <b>{call.message.chat.id}</b>\nСтатус ошибки: <code>{e}</code>")
    await call.message.answer('✉ Ваш вопрос и фото были отосланы! Ожидайте ответа от тех.поддержки.',
                              reply_markup=markupdelete)


@dp.message_handler(IsMessagePrivate(), state=send_app_from_user.photo)
async def no_photo(message: types.Message) -> None:
    """
        Обработчик запроса когда пользователь отменяет действие.

        Args:
        message (Message): The message received.

        Returns:
        None
    """
    kb_cancel = InlineKeyboardMarkup(row_width=2,
                                     inline_keyboard=[
                                         [
                                             InlineKeyboardButton(text='❌ Отменить', callback_data='quit')
                                         ]
                                     ])
    await message.answer('Пришли мне фото', reply_markup=kb_cancel)


@dp.callback_query_handler(text='quit',
                           state=[send_app_from_user.text, send_app_from_user.photo, send_app_from_user.state])
async def quit_question(call: types.CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    """
        Обработка запроса когда пользователь решает прекратить процесс отправки заявки.

        Args:
            call (CallbackQuery): The callback query received.
            state (FSMContext): State of the conversation.
            session (AsyncSession): Async database session.

        Returns:
            None
    """
    await call.answer(cache_time=1)
    await state.finish()
    await call.message.delete()
    await call.message.answer('⛔️ Вы отменили подачу заявки\n'
                              'и можете начать сначала нажав кнопку ✉ <b>Задать вопрос</b>',
                              reply_markup=kb_start_question)
    user = await select_user(user_id=call.from_user.id, session=session)
    await bot.send_message(config.tg_bot.tech_chat_id,
                           f'❌ Пользователь <b>{user.famils} {user.username}</b> из Организации <b>{user.magazin}</b> '
                           f'отменил подачу заявки!')


@dp.callback_query_handler(text_contains='reply_answer')
async def reply_answer_yes(call: types.CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    """
       Обработка запроса для ответа на заявку пользователя.

       Args:
           call (CallbackQuery): The callback query received.
           state (FSMContext): State of the conversation.
           session (AsyncSession): Async database session.

       Returns:
            None
    """
    await call.answer(cache_time=1)
    global app_id
    message_id = call.message.message_id
    admin_id = call.from_user.id
    callback_data = call.data.split(":")
    user_id = callback_data[1]
    app_id = int(callback_data[2])
    answer = call.message.text
    user = await select_user(user_id=int(user_id), session=session)
    reply_message_from_admin = await dp.bot.send_message(chat_id=config.tg_bot.tech_chat_id,
                                                         text=f"Введите ваш ответ для <b>{user.famils} {user.username}</b>:",
                                                         reply_to_message_id=answer)
    await state.update_data(user_id=user_id, app_id=app_id, message_id=message_id,
                            reply_message_from_admin=reply_message_from_admin)

    # Меняем кнопку Ответить до ответа
    kb_send_answer = InlineKeyboardMarkup(row=1)
    admin = await select_admin(user_id=admin_id, session=session)
    menu = InlineKeyboardButton(text=f'📝 Заявку взял {admin.first_name}', callback_data="answer")
    kb_send_answer.add(menu)
    await dp.bot.edit_message_reply_markup(chat_id=config.tg_bot.tech_chat_id, message_id=message_id,
                                           reply_markup=kb_send_answer)
    await answer_from_admins.text.set()


@dp.message_handler(state=answer_from_admins.text, content_types=types.ContentType.ANY)
async def mailing_text(message: types.Message, state: FSMContext, session: AsyncSession) -> None:
    """
        Обрабатывает ответы от администраторов и отправляет уведомления пользователям

        Args:
         message: types.Message - сообщение
         state: FSMContext - состояние FSM
         session: AsyncSession - сессия для асинхронного доступа к базе данных

        Returns:
         None
    """
    global message_ids
    data = await state.get_data()
    user_id = data.get('user_id')
    app_id = data.get('app_id')
    reply_message_from_admin = data.get('reply_message_from_admin')
    message_ids = data.get('message_id')

    # Обрабатываем если сообщение - это фото
    if message.content_type == "photo":
        # Получаем текст и отправляем его вместе с фото
        text = message.caption if message.caption else "Фото без текста"
        # Получаем ID ФОТО
        photo_file_id = message.photo[-1].file_id
        # Отправляем сообщение в чат пользователю
        await dp.bot.send_photo(chat_id=user_id, reply_to_message_id=reply_message_from_admin, photo=photo_file_id,
                                caption=f"💬 Новое уведомление!\nОтвет от тех.поддержки:\n\n<b>{text}</b>")

        await message.reply('✅ Вы успешно ответили на вопрос!')
        await bot.send_message(user_id, f"⚠️ Просьба <b>закрывать заявки</b> после ответа от Технической поддержки ⚠️")
        await bot.send_message(user_id, f"<b>Заявка закрыта</b> ❓❓❓", reply_markup=kb_close_the_app)

    # Обрабатываем другие типы сообщений
    else:
        text = message.text
        await dp.bot.send_message(chat_id=user_id, reply_to_message_id=reply_message_from_admin,
                                  text=f"💬 Новое уведомление!\nОтвет от тех.поддержки:\n\n<b>{text}</b>")

        # Меняем кнопку Ответить после того как ответили на заявку
        kb_send_answer = InlineKeyboardMarkup(row=1)
        menu = InlineKeyboardButton(text='✅ Ответ отправлен', callback_data="answer")
        kb_send_answer.add(menu)
        await dp.bot.edit_message_reply_markup(chat_id=config.tg_bot.tech_chat_id, message_id=message_ids,
                                               reply_markup=kb_send_answer)

        await message.reply('✅ Вы успешно ответили на вопрос!')
        await bot.send_message(user_id, f"⚠️ Просьба <b>закрывать заявки</b> после ответа от Технической поддержки ⚠️")
        await bot.send_message(user_id, f"Заявка закрыта ❓❓❓", reply_markup=kb_close_the_app)

    # Запись в БД ответа от сотрудника ТП(Администратора)
    await update_reply_applications(app_id=app_id,
                                    reply_text_admin=text,
                                    by_admin=message.from_user.id, session=session, commit=True)
    await state.finish()


@dp.callback_query_handler(IsCallbackPrivate(), text_contains='app_closed')
async def app_closed(call: types.CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    """
        Обработка запроса когда пользователь закрывает заявку.

        Args:
            call (CallbackQuery): The callback query received.
            state (FSMContext): State of the conversation.
            session (AsyncSession): Async database session.

        Returns:
            None
    """
    await call.answer(cache_time=3)
    reply_msg = await call.message.reply(f'Вы успешно <b>закрыли</b> заявку. 👍')
    await call.message.answer(f'Чтобы задать вопрос сначала,\n'
                              f'нажмите кнопку <b>✉ Задать вопрос</b>', reply_markup=kb_start_question)
    user = await select_user(user_id=call.from_user.id, session=session)
    await bot.send_message(config.tg_bot.tech_chat_id,
                           f'✅ Заявка <b>№{app_id}</b> от <b>{user.famils} {user.username}</b> из Организации <b>{user.magazin}</b> '
                           f'успешно закрыта!')

    # Изменяем статус заявки в БД
    await update_status_applications(app_id=int(app_id), session=session, status='✅ Заявка закрыта!', commit=True)

    # Меняем кнопку Ответить после закрытия заявка
    kb_send_answer = InlineKeyboardMarkup(row=1)
    menu = InlineKeyboardButton(text=f'✅ Заявка закрыта!', callback_data="answer")
    kb_send_answer.add(menu)

    # message_id из хендлера ответа на заявку
    await dp.bot.edit_message_reply_markup(chat_id=config.tg_bot.tech_chat_id, message_id=message_ids,
                                           reply_markup=kb_send_answer)
    await state.finish()
    await asyncio.sleep(5)
    await call.message.delete()
    await reply_msg.delete()


@dp.callback_query_handler(text_contains='app_open')
async def app_open(call: types.CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    """
        Обработка запроса когда пользователь не закрывает заявку.

        Args:
            call (CallbackQuery): The callback query received.
            state (FSMContext): State of the conversation.
            session (AsyncSession): Async database session.

        Returns:
            None
    """
    await call.answer(cache_time=3)
    await call.message.delete()
    await state.finish()
    await call.message.answer('<b>💬 Продолжите диалог с тех.поддержкой:</b> \n\n'
                              '<i>** Вы продолжили диалог а это значит что <b>не закрыли заявку</b> и теперь '
                              '<b>тех.поддержка</b> ждёт от вас заявки, напишите сообщение ❗️</i>')
    await send_app_from_user.text.set()
    user = await select_user(user_id=call.from_user.id, session=session)
    await bot.send_message(config.tg_bot.tech_chat_id,
                           f'💬 <i>Пользователь</i> <b>{user.famils} {user.username}</b> из <i>Организации</i> <b>{user.magazin}</b> '
                           f'не закрыл заявку, и продолжил диалог!')

    # Изменяем статус заявки в БД
    await update_status_applications(app_id=int(app_id), session=session, status='❌ Заявка не закрыта!', commit=True)
    # Меняем кнопку Ответить после закрытия заявка
    kb_send_answer = InlineKeyboardMarkup(row=1)
    btn_no_close = InlineKeyboardButton(text=f'❌ Заявка не закрыта!', callback_data="answer")
    kb_send_answer.add(btn_no_close)

    # message_id из колбэка ответа на заявку
    await dp.bot.edit_message_reply_markup(chat_id=config.tg_bot.tech_chat_id, message_id=message_ids,
                                           reply_markup=kb_send_answer)
