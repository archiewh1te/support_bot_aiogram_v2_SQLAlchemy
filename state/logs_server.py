from aiogram.dispatcher.filters.state import State, StatesGroup


class LogsServerFSM(StatesGroup):
    WaitingForPage = State()
    WaitingForDownload = State()