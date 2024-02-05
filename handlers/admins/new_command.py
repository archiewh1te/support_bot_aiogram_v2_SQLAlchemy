import logging

from aiogram.dispatcher import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from data.config import load_config
from database.function.admin_commands import select_admin, update_flag
from database.function.applications_commands import select_application
from database.function.user_commands import (select_user, update_access, update_status_reason, select_username,
                                             update_shop, delete_user, update_famils, update_username, update_phone)
from filters import IsMessageAdminCheck, IsMessagePrivate
from loader import dp, bot
from aiogram import types

from state import FSM_Notice_admin

config = load_config('.env')  # Load the configuration from .env file

lvl_name_1 = config.tg_bot.lvl_access_1
lvl_name_2 = config.tg_bot.lvl_access_2
lvl_name_3 = config.tg_bot.lvl_access_3


def extract_arg(arg: str) -> list:
    """
    Extracts arguments from a command message.

    Args:
        arg: The command message.

    Returns:
        A list of arguments extracted from the command message.
    """
    return arg.split()[1:]


"""
Новые админские команды
Команда ответа пользователям
"""


@dp.message_handler(IsMessagePrivate(), commands=['ответ', 'ot'])
async def admin_ot(message: types.Message, session: AsyncSession):
    """
    Handles the '/ответ' or '/ot' command to send a response to a user.

    Args:
        message: The message object.
        session: The AsyncSession object for database operations.
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        try:
            args = extract_arg(message.text)
            if len(args) >= 2:
                chatid = str(args[0])
                args.pop(0)
                answer = ""
                for ot in args:
                    answer += ot + " "
                await message.reply('✅ Вы успешно отправили сообщение пользователю!')
                await bot.send_message(chatid,
                                       f"💬 Новое уведомление!\nСообщение от сотрудника тех.поддержки:\n\n<b>{answer}</b>")
            else:
                await message.reply('⚠️ Укажите аргументы команды\nПример: <code>/ответ 516712732 Ваш ответ</code>')
                return
        except Exception as e:
            await message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await bot.send_message(config.tg_bot.dev_id, f"Случилась <b>ошибка</b> в чате <b>{message.chat.id}</b>\n"
                                                         f"Статус ошибки: <code>{e}</code>")


"""
Команда на доступ Пользователю для ответа на сообщения от имени Тех.Поддержки
"""


@dp.message_handler(IsMessagePrivate(), commands=['доступ', 'access'])
async def get_users_access(message: types.Message, session: AsyncSession) -> None:
    """
    Handles the '/доступ' or '/access' command to grant or revoke access to a user.

    Args:
        message: The message object.
        session: The AsyncSession object for database operations.
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        try:
            args = extract_arg(message.text)
            if len(args) == 2:
                uid = int(args[0])
                access = int(args[1])
                outmsg = ""
                if await select_user(session=session, user_id=uid):
                    if access == 0:
                        outmsg = "✅ Вы успешно сняли все доступы с этого человека!"
                    elif access == 1:
                        outmsg = f"✅ Вы успешно выдали доступ <b>{lvl_name_1}</b> данному человеку!"
                    elif access == 2:
                        outmsg = f"✅ Вы успешно выдали доступ <b>{lvl_name_2}</b> данному человеку!"
                    elif access == 3:
                        outmsg = f"✅ Вы успешно выдали доступ <b>{lvl_name_3}</b> данному человеку!"
                    else:
                        await message.reply('⚠️ Максимальный уровень доступа: <b>3</b>')
                        return
                    await update_access(access=access, user_id=uid, session=session, commit=True)
                    await message.reply(outmsg)
                    return
                else:
                    await message.reply("⚠️Этого пользователя <b>не</b> существует!")
                    return
            else:
                await message.reply('⚠️ Укажите аргументы команды\nПример: <code>/доступ 516712372 1</code>')
                return
        except Exception as e:
            await message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await bot.send_message(config.tg_bot.dev_id, f"Случилась <b>ошибка</b> в чате <b>{message.chat.id}</b>\n"
                                                         f"Статус ошибки: <code>{e}</code>")


# Команда на бан Пользователя
@dp.message_handler(IsMessagePrivate(), commands=['бан', 'ban'])
async def get_users_ban(message: types.Message, session: AsyncSession) -> None:
    """
    Handles the '/бан' or '/ban' command to ban a user.

    Args:
        message: The message object.
        session: The AsyncSession object for database operations.
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        try:
            args = extract_arg(message.text)
            if len(args) == 2:
                uid = int(args[0])
                reason = args[1]
                if await select_user(user_id=uid, session=session):
                    await update_status_reason(user_id=uid, status='baned', reason=reason, session=session, commit=True)
                    await message.reply(f'✅ Вы успешно забанили этого пользователя\nПричина: <code>{reason}</code>')
                    await bot.send_message(uid,
                                           f"⚠️Администратор <b>заблокировал</b> Вас в боте\nПричина: <code>{reason}</code>")
                    return
                else:
                    await message.reply("⚠️Этого пользователя <b>не</b> существует!")
                    return
            else:
                await message.reply('⚠️Укажите аргументы команды\nПример: <code>/бан 51623722 Причина</code>')
                return
        except Exception as e:
            await message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await bot.send_message(config.tg_bot.dev_id,
                                   f"Случилась <b>ошибка</b> в чате <b>{message.chat.id}</b>\nСтатус ошибки: <code>{e}</code>")


# Команда на разбан Пользователя
@dp.message_handler(IsMessagePrivate(), commands=['разбан', 'unban'])
async def get_users_unban(message: types.Message, session: AsyncSession) -> None:
    """
    Handles the '/разбан' or '/unban' command to unban a user.

    Args:
        message: The message object.
        session: The AsyncSession object for database operations.
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        try:
            args = extract_arg(message.text)
            if len(args) == 1:
                uid = int(args[0])
                if await select_user(user_id=uid, session=session):
                    await update_status_reason(user_id=uid, status='active', reason='no reason', session=session,
                                               commit=True)
                    await message.reply(f'✅ Вы успешно <b>разблокировали</b> этого пользователя')
                    await bot.send_message(uid, f"⚠️ Администратор <b>разблокировал</b> Вас в боте!")
                    return
                else:
                    await message.reply("⚠️ Этого пользователя <b>не</b> существует!")
                    return
            else:
                await message.reply('⚠️ Укажите аргументы команды\nПример: <code>/разбан 516272834</code>')
                return
        except Exception as e:
            await message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await bot.send_message(config.tg_bot.dev_id,
                                   f"Случилась <b>ошибка</b> в чате <b>{message.chat.id}</b>\nСтатус ошибки: <code>{e}</code>")


# Команда на получение айдидшника пользователя
@dp.message_handler(IsMessagePrivate(), commands=['айди', 'id'])
async def admin_id(message: types.Message, session: AsyncSession) -> None:
    """
    Получение айдидшника пользователя
    :param message: types.Message
    :param session: AsyncSession
    :return: None
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        try:
            args = extract_arg(message.text)
            if len(args) == 1:
                username = args[0]
                user = await select_username(username=username, session=session)
                if user:
                    await message.reply(f"🔎 Информация:\n"
                                        f"👤 Никнейм: {user.username}\n"
                                        f"🆔 Айди пользователя {user.user_id}\n")
                else:
                    await message.reply("⚠️ Этого пользователя <b>не</b> существует!")
                    return
            else:
                await message.reply('⚠️ Укажите аргументы команды\nПример: <code>/айди nosemka</code>')
                return
        except Exception as e:
            await message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await bot.send_message(config.tg_bot.dev_id,
                                   f"Случилась <b>ошибка</b> в чате <b>{message.chat.id}</b>\nСтатус ошибки: <code>{e}</code>")


# Команда на просмотр профиля Пользователя
@dp.message_handler(IsMessagePrivate(), commands=['профиль', 'profile'])
async def get_profile_admin(message: types.Message, session: AsyncSession) -> None:
    """
    Получение профиля пользователя
    :param message: types.Message
    :param session: AsyncSession
    :return: None
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        try:
            args = extract_arg(message.text)
            if len(args) == 1:
                uid = int(args[0])
                users = await select_user(user_id=uid, session=session)
                if users:
                    await message.answer(f'<b>🔎 Информарция о пользователе:</b>\n'
                                         f'<b>📍 NickName</b>:{users.tg_first_name}\n'
                                         f'<b>🆔 ID:</b> {users.user_id}\n'
                                         f'<b>🕵️‍ Статус</b>: {users.status}\n'
                                         f'<b>🔑 Доступ</b>: {users.access}\n'
                                         f'<b>👤 Фамилия</b>: {users.famils}\n'
                                         f'<b>👤 Имя</b>: {users.username}\n'
                                         f'<b>📞 Телефон</b>: {users.phone}\n'
                                         f'<b>🏢 Магазин</b>: {users.magazin}\n')
                else:
                    await message.reply("⚠️ Этого айдишника <b>не</b> существует!")
                    return
            else:
                await message.reply('⚠️ Укажите аргументы команды\nПример: <code>/профиль айди_пользователя</code>')
                return
        except Exception as e:
            await message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await bot.send_message(config.tg_bot.dev_id,
                                   f"Случилась <b>ошибка</b> в чате <b>{message.chat.id}</b>\nСтатус ошибки: <code>{e}</code>")


@dp.message_handler(IsMessagePrivate(), commands=['флаг', 'flag'])
async def get_users_unban(message: types.Message, session: AsyncSession) -> None:
    """
    Команда на предоставление прав администратора пользователю
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        try:
            args = extract_arg(message.text)
            if len(args) == 1:
                uid = int(args[0])
                if await select_admin(user_id=uid, session=session):
                    await update_flag(user_id=uid, flag='admin', session=session, commit=True)
                    await message.reply(f'✅ Вы успешно дали доступ <b>Администратора</b> для этого пользователя.')
                    await bot.send_message(uid,
                                           f"⚠️ Администратор <b>дал вам права</b> ознакомтесь со списком доступных "
                                           f"команд <code>/clist</code> !")
                    return
                else:
                    await message.reply("⚠️ Этого пользователя <b>не</b> существует!")
                    return
            else:
                await message.reply('⚠️ Укажите аргументы команды\nПример: <code>/флаг 516272834</code>')
                return
        except Exception as e:
            await message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await bot.send_message(config.tg_bot.dev_id,
                                   f"Случилась <b>ошибка</b> в чате <b>{message.chat.id}</b>\nСтатус ошибки: <code>{e}</code>")


@dp.message_handler(IsMessagePrivate(), commands=['унфлаг', 'unflag'])
async def get_users_unban(message: types.Message, session: AsyncSession) -> None:
    """
    Команда на снятие прав администратора у пользователя
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        try:
            args = extract_arg(message.text)
            if len(args) == 1:
                uid = int(args[0])
                if await select_admin(user_id=uid, session=session):
                    await update_flag(user_id=uid, flag='noadmin', session=session, commit=True)
                    await message.reply(f'✅ Вы успешно сняли доступ <b>Администратора</b> с этого пользователя.')
                    await bot.send_message(uid, f"⚠️ Администратор <b>снял с вас права</b>!")
                    return
                else:
                    await message.reply("⚠️ Этого пользователя <b>не</b> существует!")
                    return
            else:
                await message.reply('⚠️ Укажите аргументы команды\nПример: <code>/унфлаг 516272834</code>')
                return
        except Exception as e:
            await message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await bot.send_message(config.tg_bot.dev_id,
                                   f"Случилась <b>ошибка</b> в чате <b>{message.chat.id}</b>\nСтатус ошибки: <code>{e}</code>")


@dp.message_handler(IsMessagePrivate(), commands=['магазин', 'magazin'])
async def get_edit_magazin(message: types.Message, session: AsyncSession) -> None:
    """
    Команда на изменение магазина пользователя
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        try:
            args = extract_arg(message.text)
            if len(args) == 2:
                uid = int(args[0])
                magazin = args[1]
                if await select_user(user_id=uid, session=session):
                    await update_shop(user_id=uid, magazin=magazin, session=session, commit=True)
                    await message.reply(
                        f'✅ Вы успешно сменили  <b>Организацию</b> для этого пользователя на <code>{magazin}</code>')
                    return
                else:
                    await message.reply("⚠️ Этого пользователя <b>не</b> существует!")
                    return
            else:
                await message.reply(
                    '⚠️ Укажите аргументы команды\nПример: <code>/магазин 51623722 НазваниеОрганизации</code>')
                return
        except Exception as e:
            await message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await bot.send_message(config.tg_bot.dev_id,
                                   f"Случилась <b>ошибка</b> в чате <b>{message.chat.id}</b>\nСтатус ошибки: <code>{e}</code>")


@dp.message_handler(IsMessagePrivate(), commands=['удалить', 'del'])
async def get_profile_delete(message: types.Message, session: AsyncSession) -> None:
    """
    Команда на удаление профиля пользователя
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        try:
            args = extract_arg(message.text)
            if len(args) == 1:
                uid = int(args[0])
                if await select_user(user_id=uid, session=session):
                    await delete_user(user_id=uid, session=session, commit=True)
                    await message.reply(f'✅ Вы успешно удалили Пользователя с 🆔<code>{uid}</code>')
                else:
                    await message.reply("⚠️ Этого айдишника <b>не</b> существует!")
                    return
            else:
                await message.reply('⚠️ Укажите аргументы команды\nПример: <code>/удалить айди_пользователя</code>')
                return
        except Exception as e:
            await message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await bot.send_message(config.tg_bot.dev_id,
                                   f"Случилась <b>ошибка</b> в чате <b>{message.chat.id}</b>\nСтатус ошибки: <code>{e}</code>")


@dp.message_handler(IsMessagePrivate(), commands=['фамилия', 'famil'])
async def edit_famil(message: types.Message, session: AsyncSession) -> None:
    """
    Команда на изменение фамилии пользователя
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        try:
            args = extract_arg(message.text)
            if len(args) == 2:
                uid = int(args[0])
                famils = args[1]
                if await select_user(user_id=uid, session=session):
                    await update_famils(user_id=uid, famils=famils, session=session, commit=True)
                    await message.reply(
                        f'✅ Вы успешно сменили  <b>Фамилию</b> для этого пользователя на <code>{famils}</code>')
                    return
                else:
                    await message.reply("⚠️ Этого пользователя <b>не</b> существует!")
                    return
            else:
                await message.reply(
                    '⚠️ Укажите аргументы команды\nПример: <code>/фамилия 51623722 фамилия_пользователя</code>')
                return
        except Exception as e:
            await message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await bot.send_message(config.tg_bot.dev_id,
                                   f"Случилась <b>ошибка</b> в чате <b>{message.chat.id}</b>\nСтатус ошибки: <code>{e}</code>")


@dp.message_handler(IsMessagePrivate(), commands=['имя', 'name'])
async def edit_user_name(message: types.Message, session: AsyncSession) -> None:
    """
    Команда на изменение имени пользователя
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        try:
            args = extract_arg(message.text)
            if len(args) == 2:
                uid = int(args[0])
                username = args[1]
                if await select_user(uid):
                    await update_username(user_id=uid, username=username, session=session, commit=True)
                    await message.reply(
                        f'✅ Вы успешно сменили  <b>Имя</b> для этого пользователя на <code>{username}</code>')
                    return
                else:
                    await message.reply("⚠️ Этого пользователя <b>не</b> существует!")
                    return
            else:
                await message.reply('⚠️ Укажите аргументы команды\nПример: <code>/имя 51623722 имя_пользователя</code>')
                return
        except Exception as e:
            await message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await bot.send_message(config.tg_bot.dev_id,
                                   f"Случилась <b>ошибка</b> в чате <b>{message.chat.id}</b>\nСтатус ошибки: <code>{e}</code>")


@dp.message_handler(IsMessagePrivate(), commands=['номер', 'number'])
async def edit_number_phone(message: types.Message, session: AsyncSession) -> None:
    """
    Команда на изменение номера телефона пользователя
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        try:
            args = extract_arg(message.text)
            if len(args) == 2:
                uid = int(args[0])
                number = args[1]
                if await select_user(user_id=uid, session=session):
                    await update_phone(user_id=uid, phone=number, session=session, commit=True)
                    await message.reply(
                        f'✅ Вы успешно сменили <b>номер телефона</b> этого пользователя на <code>{number}</code>')
                    return
                else:
                    await message.reply("⚠️ Этого пользователя <b>не</b> существует!")
                    return
            else:
                await message.reply('⚠️ Укажите аргументы команды\nПример: <code>/номер 51623722 номер_телефона</code>')
                return
        except Exception as e:
            await message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await bot.send_message(config.tg_bot.dev_id,
                                   f"Случилась <b>ошибка</b> в чате <b>{message.chat.id}</b>\nСтатус ошибки: <code>{e}</code>")


# Команда на просмотр заявок
@dp.message_handler(IsMessagePrivate(), commands=['список', 'applist'])
async def get_info_app(message: types.Message, session: AsyncSession) -> None:
    """
    Команда на просмотр заявок
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        try:
            args = extract_arg(message.text)
            if len(args) == 1:
                id = int(args[0])
                app = await select_application(app_id=id, session=session)
                if app:
                    await message.answer(f'🔎 <b>Информарция о Заявке:</b>\n'
                                         f'<b>🆔 Номер заявки:</b> {app.app_id}\n'
                                         f'<b>📍 NickName</b>: {app.tg_first_name}\n'
                                         f'<b>🆔 ID:</b> {app.user_id}\n'
                                         f'<b>👤 Фамилия</b>: {app.famils}\n'
                                         f'<b>👤 Имя</b>: {app.username}\n'
                                         f'<b>📞 Телефон</b>: {app.phone}\n'
                                         f'<b>🏢 Магазин</b>: {app.magazin}\n'
                                         f'<b>Текст</b>: <code>{app.text_app}</code>\n'
                                         f'<b>Кто отвечал:</b> {app.by_admin}\n'
                                         f'<b>Ответ от ТП</b>: <code>{app.reply_text_admin}</code>\n')

                else:
                    await message.reply("⚠️ Этого айдишника заявки <b>не</b> существует!")
                    return
            else:
                await message.reply('⚠️ Укажите аргументы команды\nПример: <code>/applist ID_Заявки</code>')
                return
        except Exception as e:
            await message.answer(f"Упс! <b>Ошибка!</b> Не переживайте, ошибка уже <b>отправлена</b> разработчику.")
            await bot.send_message(config.tg_bot.dev_id,
                                   f"Случилась <b>ошибка</b> в чате <b>{message.chat.id}</b>\nСтатус ошибки: <code>{e}</code>")


@dp.message_handler(IsMessagePrivate(), commands=['клист', 'clist'])
async def admin_command_list(message: types.Message, session: AsyncSession) -> None:
    """
    Команда на вывод списка команд для администраторов
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        await message.answer(f'<b>Команды админа:</b>\n'
                             f'<code>/ответ id ТЕКСТ </code> - <b>ответить пользователю от имени бота</b>\n'
                             f'<code>/бан id причина </code> - <b>забанить пользователя у бота</b>\n'
                             f'<code>/разбан id </code> - <b>снять бан пользователя</b>\n'
                             f'<code>/нотис </code> - <b>отправить уведомление всем сотрудникам ТП</b>\n'
                             f'<code>/профиль ID-Пользователя </code> - <b>Посмотреть профиль пользователя</b>\n'
                             f'<code>/флаг ID-Администратора </code> - <b>Дать права Администратора</b>\n'
                             f'<code>/унфлаг ID-Администратора </code> - <b>Снять права Администратора</b>\n'
                             f'<code>/магазин ID-Пользователя НазваниеОрганизации </code> - <b>Сменить организацию у пользователя</b>\n'
                             f'<code>/удалить ID-Пользователя </code> - <b>Удалить пользователя из БД</b>\n'
                             f'<code>/фамилия ID-Пользователя Фамилия_Пользователя</code> - <b>Сменить Фамилию у пользователя</b>\n'
                             f'<code>/имя ID-Пользователя Фамилия_Пользователя</code> - <b>Сменить Имя у пользователя</b>\n'
                             f'<code>/номер ID-Пользователя Номер_Пользователя</code> - <b>Сменить номер у пользователя</b>\n'
                             f'<code>/applist ID-Заявки</code> - <b>Узнать информацию по заявке</b>\n'
                             f'<code>/paneladm</code> - <b>Панель Администратора</b>')


@dp.message_handler(IsMessagePrivate(), commands=['нотис', 'notice'])
async def notice_admin(message: types.Message, session: AsyncSession) -> None:
    """
    Команда для отправки уведомления тех.поддержке
    """
    admin_filter = IsMessageAdminCheck(session_pool=session)
    if await admin_filter.check(message):
        await message.answer(f"✏Введите текст для отправки уведомления тех.поддержке:")
        await FSM_Notice_admin.text.set()


@dp.message_handler(state=FSM_Notice_admin.text, content_types=['photo', 'text'])
async def send_notice(message: types.Message, state: FSMContext) -> None:
    async with state.proxy() as data:
        if (message.content_type == 'photo'):
            data['text'] = message.caption
        else:
            data['text'] = message.text
    await state.finish()
    if (message.chat.username == None):
        who = "Ник не установлен"
    else:
        who = "@" + message.from_user.first_name
    question = data['text']

    if (message.content_type == 'photo'):
        ph = message.photo[0].file_id
        await message.reply(f"✉ Ваше уведомление для Тех Поддержки было отослано.")
        await bot.send_photo(ph,
                             caption=f"✉ | ❗️❗️❗️Новое уведомление для Тех Поддержки❗️❗️❗️\nОт: {message.from_user.first_name}\n"
                                     f"Текст: ⚠️<code>{data['text']}</code>⚠️\n\n")

    else:
        await message.reply(f"✉ Ваше уведомление для Тех Поддержки было отослано.")
        for admin in config.tg_bot.admin_ids:
            try:
                text = (f"✉ | ❗️❗️❗️Новое уведомление для Тех Поддержки❗️❗️❗️\nОт: {message.from_user.first_name}\n"
                        f"Текст: ⚠️<b>{data['text']}</b>⚠️\n\n")
                await bot.send_message(chat_id=admin, text=text)
            except Exception as err:
                logging.exception(err)
