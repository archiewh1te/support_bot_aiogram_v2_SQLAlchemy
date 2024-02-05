from aiogram.dispatcher.filters.state import StatesGroup, State


# для Админ панели
class Shops_add(StatesGroup):
    name = State()
    prefix = State()
    description = State()