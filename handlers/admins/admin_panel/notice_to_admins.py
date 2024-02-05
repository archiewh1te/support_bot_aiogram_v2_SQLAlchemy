from aiogram import types
from aiogram.dispatcher import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.exceptions import ChatNotFound
from sqlalchemy.ext.asyncio import AsyncSession

from data.config import load_config
from database.function.admin_commands import select_all_admins
from state import send_notice_alladmins
from loader import dp, bot
from filters import IsCallbackPrivate, IsMessagePrivate, IsCallbackAdminCheck

config = load_config('.env')  # Load the configuration from .env file


# ---------------------------------БЛОК ОТПРАВКИ УВЕДОМЛЕНИЯ ВСЕМ СОТРУДНИКАМ ТП----------------------------------------


@dp.callback_query_handler(IsCallbackPrivate(), text="notice_all_admins")
async def get_send_notice_admins(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
        Обработчик отправки уведомлений всем администраторам.

        Args:
            call (types.CallbackQuery): The callback query received.
            session (AsyncSession): Async database session.

        Returns:
            None
        """
    await call.answer(cache_time=1)
    global msg_text_start
    admin_filter = IsCallbackAdminCheck(session_pool=session)
    if await admin_filter.check(call):
        kb_cancel = InlineKeyboardMarkup(row_width=1,
                                         inline_keyboard=[
                                             [
                                                 InlineKeyboardButton(text='❌ Отменить', callback_data='quit')
                                             ]
                                         ])
        msg_text_start = await call.message.answer(f'✏ Введите текст для отправки уведомления тех.поддержке:',
                                                   reply_markup=kb_cancel)
        await send_notice_alladmins.text.set()


@dp.message_handler(IsMessagePrivate(), state=send_notice_alladmins)
async def notice_text(message: types.Message, state: FSMContext) -> None:
    """
        Начало состояния отправки.

        Args:
            message: types.Message - The Message object triggering the handler.
            state: FSMContext - The state of the current conversation.

        Returns:
            None
        """
    global msg_answer_main
    await msg_text_start.delete()
    answer = message.text

    kb_main_menu = InlineKeyboardMarkup(row_width=1)
    btn_add_photo = InlineKeyboardButton(text='📷 Добавить фотографию', callback_data='add_photo')
    kb_main_menu.row(btn_add_photo)
    btn_send = InlineKeyboardButton(text='⬆️ Отправить', callback_data='next')
    kb_cancel = InlineKeyboardButton(text='❌ Отменить', callback_data='quit')
    kb_main_menu.row(btn_send, kb_cancel)

    await state.update_data(text=answer)
    msg_answer_main = await message.answer(text=f'<b>{answer}</b>', reply_markup=kb_main_menu)
    await bot.delete_message(message.chat.id, message.message_id)
    await send_notice_alladmins.state.set()


@dp.callback_query_handler(text='next', state=send_notice_alladmins.state)
async def start_notice(call: types.CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    """
        Обработчик отправки уведомлений при нажатии на кнопку отправить когда написали только текст.

        Args:
            call (types.CallbackQuery): The callback query received.
            state: FSMContext - The state of the current conversation.
            session (AsyncSession): Async database session.

        Returns:
            None
        """
    await call.answer(cache_time=1)
    await msg_answer_main.delete()
    admins = await select_all_admins(session=session)
    data = await state.get_data()
    text = data.get('text')
    await state.finish()
    for admin in admins:
        try:
            await dp.bot.send_message(chat_id=admin.user_id,
                                      text=f"✉ | ❗️❗️❗️Новое уведомление для Тех Поддержки❗️❗️❗️\n"
                                           f"Сообщение:\n\n"
                                           f"<b>{text}</b>\n")
        except ChatNotFound:
            await call.message.answer('✉ Ваше уведомление для всех пользователей было разослано.')
            continue
        except Exception as e:
            await call.message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await dp.bot.send_message(chat_id=config.tg_bot.dev_id, text=
            f"Случилась <b>ошибка</b> в чате <b>{call.message.from_user.id}</b>\nСтатус "
            f"ошибки: <code>{e}</code>")
    await call.message.answer('✉ Ваше уведомление для всех администраторов  было разослано.')


@dp.callback_query_handler(text='add_photo', state=send_notice_alladmins.state)
async def add_photo(call: types.CallbackQuery) -> None:
    """
        Обработчик при нажатии добавить фото.

        Args:
            call (types.CallbackQuery): The callback query received.

        Returns:
            None
        """
    await call.answer(cache_time=1)
    global msg_photo
    await msg_answer_main.delete()
    msg_photo = await call.message.answer('<b>Пришлите фото: </b>')
    await send_notice_alladmins.photo.set()


@dp.message_handler(IsMessagePrivate(), state=send_notice_alladmins.photo, content_types=types.ContentType.PHOTO)
async def send_text(message: types.Message, state: FSMContext) -> None:
    """
        Обработчик который ожидает фото.

        Args:
            message: types.Message - The Message object triggering the handler.
            state: FSMContext - The state of the current conversation.

        Returns:
            None
        """
    await msg_photo.delete()
    global msg_photo_text
    photo_file_id = message.photo[-1].file_id
    await state.update_data(photo=photo_file_id)
    data = await state.get_data()
    text = data.get('text')
    photo = data.get('photo')
    await bot.delete_message(message.chat.id, message.message_id)
    kb_photo_menu = InlineKeyboardMarkup(row_width=2,
                                         inline_keyboard=[
                                             [
                                                 InlineKeyboardButton(text='⬆️ Отправить', callback_data='next'),
                                                 InlineKeyboardButton(text='❌ Отменить', callback_data='quit')
                                             ]
                                         ])
    msg_photo_text = await message.answer_photo(photo=photo, caption=f'<b>{text}</b>', reply_markup=kb_photo_menu)


@dp.callback_query_handler(text='next', state=send_notice_alladmins.photo)
async def get_start_notice(call: types.CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    """
        Обработчик отправки уведомлений при нажатии на кнопку отправить когда написали текст и добавили фото.

        Args:
            call (types.CallbackQuery): The callback query received.
            state: FSMContext - The state of the current conversation.
            session (AsyncSession): Async database session.

        Returns:
            None
        """
    await call.answer(cache_time=1)
    await msg_photo_text.delete()
    admins = await select_all_admins(session=session)
    data = await state.get_data()
    text = data.get('text')
    photo = data.get('photo')
    await state.finish()
    for admin in admins:
        try:
            await dp.bot.send_photo(chat_id=admin.user_id, photo=photo,
                                    caption=f"✉ | ❗️❗️❗️Новое уведомление от Тех Поддержки❗️❗️❗️\n"
                                            f"Сообщение:\n\n"
                                            f"<b>{text}</b>\n")
        except ChatNotFound:
            await call.message.answer('✉ Ваше уведомление для всех пользователей было разослано.')
            continue
        except Exception as e:
            await call.message.answer(
                f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await dp.bot.send_message(config.tg_bot.dev_id,
                                      f"Случилась <b>ошибка</b> в чате <b>{call.message.from_user.id}</b>\nСтатус "
                                      f"ошибки: <code>{e}</code>")
    await call.message.answer('✉ Ваше уведомление для всех администраторов  было разослано.')


@dp.message_handler(IsCallbackPrivate(), state=send_notice_alladmins.photo)
async def no_photo(message: types.Message) -> None:
    kb_cancel = InlineKeyboardMarkup(row_width=2,
                                     inline_keyboard=[
                                         [
                                             InlineKeyboardButton(text='❌ Отменить', callback_data='quit')
                                         ]
                                     ])
    await message.answer('Пришли мне фото', reply_markup=kb_cancel)


@dp.callback_query_handler(text='quit',
                           state=[send_notice_alladmins.text, send_notice_alladmins.photo, send_notice_alladmins.state])
async def quit_notice_admins(call: types.CallbackQuery, state: FSMContext) -> None:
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
    await call.message.answer('❌ Уведомление отменено')
# ---------------------------------КОНЕЦ БЛОКА ОТПРАВКИ УВЕДОМЛЕНИЯ ВСЕМ СОТРУДНИКАМ ТП---------------------------------
