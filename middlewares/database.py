from typing import Callable, Dict, Any, Awaitable
from aiogram import Dispatcher
from aiogram.dispatcher.middlewares import BaseMiddleware
from aiogram.types import CallbackQuery, Message


class DatabaseMiddleware(BaseMiddleware):
    def __init__(self, session_pool) -> None:
        super().__init__()
        self.session_pool = session_pool

    async def on_process_message(
            self,
            message: Message,
            data: dict
    ) -> Any:
        async with self.session_pool() as session:
            data['session'] = session

    async def on_process_callback_query(
            self,
            query: CallbackQuery,
            data: dict
    ) -> Any:
        async with self.session_pool() as session:
            data['session'] = session
