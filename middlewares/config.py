from typing import Callable, Dict, Any, Awaitable
from aiogram import Dispatcher
from aiogram.dispatcher.middlewares import BaseMiddleware
from aiogram.types import CallbackQuery, Message


class ConfigMiddleware(BaseMiddleware):
    def __init__(self, config) -> None:
        super().__init__()
        self.config = config

    async def on_process_message(
            self,
            message: Message,
            data: dict
    ) -> Any:
        data['config'] = self.config

    async def on_process_callback_query(
            self,
            query: CallbackQuery,
            data: dict
    ) -> Any:
        data['config'] = self.config
