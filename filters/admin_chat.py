from aiogram import types
from aiogram.dispatcher.filters import BoundFilter
from database.function.admin_commands import select_admin_filter


class IsCallbackAdminCheck(BoundFilter):
    def __init__(self, session_pool):
        self.admin_session = session_pool

    async def check(self, call: types.CallbackQuery) -> bool:
        """
            Функция которая проверяет является ли пользователь администратором при использовании CallbackQuery хендлера.

            Args:
                call (:obj:`types.CallbackQuery`): The callback query object that triggered the check.

            Returns:
                bool: True if the user is an admin, False otherwise.
        """
        if await select_admin_filter(user_id=call.from_user.id, flag='admin', session=self.admin_session):
            return True
        else:
            await call.message.answer('⛔️Вы не Администратор! Данная команда не доступна⛔️')
            return False


class IsMessageAdminCheck(BoundFilter):
    def __init__(self, session_pool):
        self.admin_session = session_pool

    async def check(self, message: types.Message) -> bool:
        """
            Функция которая проверяет является ли пользователь администратором при использовании types.Message хендлера.

            Args:
                message (:obj:`types.Message`): The message object that triggered the check.

            Returns:
                bool: True if the user is an admin, False otherwise.
        """
        if await select_admin_filter(user_id=message.from_user.id, flag='admin', session=self.admin_session):
            return True
        else:
            await message.answer('⛔️ Вы не Администратор! Данная команда не доступна ⛔️')
            return False
