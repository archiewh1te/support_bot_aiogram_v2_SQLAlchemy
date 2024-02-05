from aiogram import types
from aiogram.dispatcher.filters import BoundFilter


class IsMessagePrivate(BoundFilter):
    async def check(self, message: types.Message) -> bool:
        """
            Проверяет являет ли сообщение из приватного чата в types.Message хендлерах.

            Args:
                message (:obj:`types.Message`): The message object to check.

            Returns:
                bool: True if the message is from a private chat, False otherwise.
        """
        return message.chat.type == types.ChatType.PRIVATE


class IsCallbackPrivate(BoundFilter):
    async def check(self, call: types.CallbackQuery) -> bool:
        """
            Проверяет являет ли сообщение из приватного чата в types.CallbackQuery хендлерах.

            Args:
                call (:obj:`types.CallbackQuery`): The callback query object to check.

            Returns:
                bool: True if the callback query is from a private chat, False otherwise.
        """
        return call.message.chat.type == types.ChatType.PRIVATE
