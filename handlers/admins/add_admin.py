from aiogram import types
from sqlalchemy.ext.asyncio import AsyncSession

from data.config import load_config
from database.function.admin_commands import create_admin
from loader import dp, bot
from filters import IsMessagePrivate, IsMessageAdminCheck
from utils.misc import rate_limit

config = load_config('.env')


@rate_limit(limit=3)
@dp.message_handler(IsMessagePrivate(), text='/newadmin')
async def admins_add(message: types.Message, session: AsyncSession) -> None:
    """
        Обработчик для регистрации администраторов.

        Args:

            message: types.Message - Объект сообщения
            session: AsyncSession - Сессия AsyncSession
    """
    try:
        admin_filter = IsMessageAdminCheck(session_pool=session)
        if await admin_filter.check(message):
            await message.answer(
                f'Привет <a href="tg://user?id={message.from_user.id}">{message.from_user.first_name}</a>!\n'
                f'Вы попали в раздел администраторов\n'
                f'<code>/clist</code> - <b>Список доступных команд</b>\n')

    except:
        await create_admin(session=session, user_id=message.from_user.id,
                           first_name=message.from_user.first_name,
                           last_name=message.from_user.last_name,
                           user_name=message.from_user.username,
                           status='active',
                           flag='noadmin',
                           access=int(0), commit=True)
        await message.answer('Вы теперь добавлены как сотрудник техподдержки, ожидайте свои права Администратора')
        await bot.send_message(config.tg_bot.tech_chat_id, f"У нас новый сотрудник Тех.Поддержки\n"
                                                           f"<b>Ник:</b> <a href='tg://user?id={message.from_user.id}'>{message.from_user.first_name}</a>!\n"
                                                           f"<b>Айди:</b> {message.from_user.id}")
