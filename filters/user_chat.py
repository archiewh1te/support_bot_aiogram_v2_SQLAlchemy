from aiogram import types
from aiogram.dispatcher.filters import BoundFilter
from database.function.user_commands import select_user_filter, select_user
from keyboards.inline.users import kb_regisration_user, kb_req_unban


class IsCallbackUserCheck(BoundFilter):
    def __init__(self, session_pool):
        self.user_session = session_pool

    async def check(self, call: types.CallbackQuery) -> bool:
        """
            Проверка пользователя активный ли у него статус БД в мессадж хендлерах.
        """
        if await select_user_filter(user_id=call.from_user.id, status='active', session=self.user_session):
            return True
        else:
            await call.message.answer('⛔️ Вы забанены! Данная команда не доступна ⛔️', reply_markup=kb_req_unban)
            return False


class IsMessageUserCheckActive(BoundFilter):
    def __init__(self, session_pool):
        self.user_session = session_pool

    async def check(self, message: types.Message) -> bool:
        """
            Проверка пользователя активный ли у него статус БД в мессадж хендлерах.
        """
        if await select_user_filter(user_id=message.from_user.id, status='active', session=self.user_session):
            return True
        else:
            await message.answer('⛔️ Вы забанены! Данная команда не доступна ⛔️', reply_markup=kb_req_unban)
            return False


class IsMessageCheckReg(BoundFilter):
    def __init__(self, session_pool):
        self.user_session = session_pool

    async def check(self, message: types.Message) -> bool:
        """
            Проверка регистрации у пользователя в БД.
        """
        if await select_user(user_id=message.from_user.id, session=self.user_session):
            return True
        else:
            await message.answer(
                f'Приветствую тебя @<a href="tg://user?id={message.from_user.id}">{message.from_user.first_name}</a>!\n'
                f'Вы попали в <b>тех.поддержку</b> 🛠\n'
                f'Для продолжения вам нужно зарегистрироваться, '
                'нажмите клавишу 📝<b>Регистрация</b> или воспользуйтесь командой <b>/reg</b>',
                reply_markup=kb_regisration_user)
            return False
