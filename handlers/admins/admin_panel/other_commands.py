from aiogram import types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy.ext.asyncio import AsyncSession
from loader import dp
from filters import IsCallbackPrivate, IsCallbackAdminCheck


# ----------------------------------------- БЛОК СПИСКА ОБЫЧНЫХ КОМАНД -------------------------------------------------

@dp.callback_query_handler(IsCallbackPrivate(), text='list_cmd')
async def get_list_command(call: types.CallbackQuery, session: AsyncSession):
    """
        Обработчик отправки списка команд администратора.

        Args:
            call (types.CallbackQuery): The callback query received.
            session (AsyncSession): Async database session.

        Returns:
            None
        """
    global message_list
    await call.answer(cache_time=1)
    admin_filter = IsCallbackAdminCheck(session_pool=session)
    if await admin_filter.check(call):
        kb_delete_list_cmd = InlineKeyboardMarkup(row_width=1)
        btn_del_list_cmd = InlineKeyboardButton(text='🗑 Удалить сообщение', callback_data='del_list_cmd')
        kb_delete_list_cmd.add(btn_del_list_cmd)
        message_list = await call.message.answer(f'<b>Команды админа:</b>\n'
                                                     f'<code>/ответ id ТЕКСТ </code> - <b>ответить пользователю от имени '
                                                     f'бота</b>\n'
                                                     f'<code>/бан id причина </code> - <b>забанить пользователя у бота</b>\n'
                                                     f'<code>/разбан id </code> - <b>снять бан пользователя</b>\n'
                                                     f'<code>/нотис </code> - <b>отправить уведомление всем сотрудникам ТП</b>\n'
                                                     f'<code>/профиль ID-Пользователя </code> - <b>Посмотреть профиль '
                                                     f'пользователя</b>\n'
                                                     f'<code>/флаг ID-Администратора </code> - <b>Дать права '
                                                     f'Администратора</b>\n'
                                                     f'<code>/унфлаг ID-Администратора </code> - <b>Снять права '
                                                     f'Администратора</b>\n'
                                                     f'<code>/магазин ID-Пользователя НазваниеОрганизации </code> - '
                                                     f'<b>Сменить организацию у пользователя</b>\n'
                                                     f'<code>/удалить ID-Пользователя </code> - <b>Удалить пользователя из БД</b>\n'
                                                     f'<code>/фамилия ID-Пользователя Фамилия_Пользователя</code> - <b>Сменить Фамилию у пользователя</b>\n'
                                                     f'<code>/имя ID-Пользователя Фамилия_Пользователя</code> - <b>Сменить Имя у пользователя</b>\n'
                                                     f'<code>/номер ID-Пользователя Номер_Пользователя</code> - <b>Сменить номер у пользователя</b>\n'
                                                     f'<code>/applist ID-Заявки</code> - <b>Узнать информацию по заявке</b>\n'
                                                     f'<code>/paneladm</code> - <b>Панель Администратора</b>',
                                                     reply_markup=kb_delete_list_cmd)


@dp.callback_query_handler(text_contains='del_list_cmd')
async def get_del_message_info(call: types.CallbackQuery):
    """
        Обработчик кнопки для удаления сообщения.

        Args:
            call: types.CallbackQuery - The CallbackQuery object triggering the handler.

        Returns:
            None
        """
    await call.answer(cache_time=1)
    await message_list.delete()
# ------------------------------------------------КОНЕЦ БЛОКА СПИСКА ОБЫЧНЫХ КОМАНД-------------------------------------
