from aiogram.dispatcher.filters.state import StatesGroup, State


class edit_name_shop(StatesGroup):
    text = State()


class edit_prefix_shop(StatesGroup):
    text = State()


class edit_desc_shop(StatesGroup):
    text = State()
