from aiogram import types
from sqlalchemy.ext.asyncio import AsyncSession

from data.config import load_config
from database.function.user_commands import select_user
from filters.user_chat import IsMessageCheckReg, IsMessageUserCheckActive
from keyboards.inline.users import kb_start_question
from loader import dp
from utils.misc import rate_limit
from filters import IsMessagePrivate

config = load_config('.env')  # Load the configuration from .env file


@rate_limit(limit=5)
@dp.message_handler(IsMessagePrivate(), commands=['старт', 'start'])
async def client_start(message: types.Message, session: AsyncSession) -> None:
    """
        Хэндлер при команде /start или при нажатии кнопки "Запустить бота"
    """
    user_filter_reg = IsMessageCheckReg(session_pool=session)
    if await user_filter_reg.check(message):
        user_filter_active = IsMessageUserCheckActive(session_pool=session)
        if await user_filter_active.check(message):
            await message.answer(
                f'Приветствую тебя @<a href="tg://user?id={message.from_user.id}">{message.from_user.first_name}</a>!\n'
                f'✅ Вы уже <b>зарегистрированы!</b>\n'
                f'Вы попали в <b>тех.поддержку</b> 🛠\n'
                f'Чтобы начать нажмите кнопку <b>✉Задать вопрос</b>\n'
                , reply_markup=kb_start_question)


@rate_limit(limit=5)
@dp.message_handler(IsMessagePrivate(), commands=['мойпрофиль', 'myprofile'])
async def get_profile(message: types.Message, session: AsyncSession) -> None:
    """
        Команда просмотра профиля пользователя
    """
    user = await select_user(user_id=message.from_user.id, session=session)
    status_text = ""

    if user.status == "active":
        status_text = "✅ Активный"
    else:
        status_text = "❌ Заблокированный"  # Если статус не "active"

    await message.answer(f'📊 <b>Ваш профиль:</b>\n\n'
                         f'🆔 <code>{user.user_id}</code>\n'
                         f'👤 Ваше Имя: <b>{user.username}</b>\n'
                         f'👤 Ваша Фамилия: <b>{user.famils}</b>\n'
                         f'👥 Юзернейм: <b><a href="tg://user?id={message.from_user.id}">{message.from_user.first_name}</a></b>\n'
                         f'🕵️‍ Статус: <b>{status_text}</b>\n'
                         f'📞 Телефон: <code>{user.phone}</code>\n'
                         f'🏢 Магазин: <b>{user.magazin}</b>\n')


@dp.callback_query_handler(text='request_unblock')
async def req_unban(call: types.CallbackQuery, session: AsyncSession) -> None:
    """
        Обработка нажатия кнопки "Запрос на разблокировку"
    """
    await call.answer(cache_time=1)
    user = await select_user(user_id=call.from_user.id, session=session)
    await dp.bot.send_message(config.tg_bot.dev_id, text=f'<b>🔓 Заявка на снятие бана</b>\n\n'f'<b>👥 Мои '
                                                         f'данные:</b>\n\n| <code>{user.user_id}</code> | <b><a '
                                                         f'href="tg://user?id={call.from_user.id}">'
                                                         f'{call.from_user.first_name}</a></b> |\n'
                                                         f'| {user.famils} {user.username} | '
                                                         f'{user.magazin} |\n'
                                                         f'➖➖➖➖➖➖➖➖➖➖➖➖➖➖➖\n\n'
                                                         f'<b>🚫 Причина:</b> {user.reason}')
    await call.message.answer('✅ Запрос отправлен Администратору, ожидайте, с вами свяжутся.')
