from aiogram import types
from filters import IsMessagePrivate, IsCallbackPrivate
from keyboards.inline.admins import kb_adm_pnl, kb_profile_pnl, kb_edit_pnl, kb_notice_pnl, kb_applications_pnl
from keyboards.inline.admins.menu_admin_panel import kb_store_pnl, kb_edit_store_menu, kb_menu_logs
from loader import dp


@dp.message_handler(IsMessagePrivate(), commands=['paneladm'])
async def get_panel(message: types.Message):
    """
    Обработчик команды /paneladm. Отправляет сообщение с меню админ-панели.

    Args:
      message (types.Message): Объект сообщения

    Returns:
    None
    """
    await message.answer('<b>👮🏼‍♂️ Меню Админ Панели</b>', reply_markup=kb_adm_pnl)


@dp.callback_query_handler(text='cancel')
async def get_cancel(call: types.CallbackQuery):
    """
    Обработчик для команды 'cancel' в коллбек-запросе. Отменяет действие и отображает меню админ-панели.

    Args:
      call (types.CallbackQuery): Объект коллбек-запроса

    Returns:
    None
    """
    await call.answer(cache_time=1)
    await call.message.edit_text('<b>👮🏼‍ Меню Админ Панели</b>', reply_markup=kb_adm_pnl)


@dp.callback_query_handler(text='profile')
async def get_profile(call: types.CallbackQuery):
    """
    Обработчик для команды 'profile' в коллбек-запросе. Отображает меню пользователя.

    Args:
      call (types.CallbackQuery): Объект коллбек-запроса

    Returns:
    None
    """
    await call.answer(cache_time=1)
    await call.message.edit_text('<b>👤 Меню Пользователи</b>', reply_markup=kb_profile_pnl)


@dp.callback_query_handler(text='edit')
async def get_edit(call: types.CallbackQuery):
    """
    Обработчик для команды 'edit' в коллбек-запросе. Отображает меню редактирования.

    Args:
      call (types.CallbackQuery): Объект коллбек-запроса

    Returns:
    None
    """
    await call.answer(cache_time=1)
    await call.message.edit_text('<b>✏️ Меню Редактирования</b>', reply_markup=kb_edit_pnl)


@dp.callback_query_handler(text='notice')
async def get_notice(call: types.CallbackQuery):
    """
        Обработчик для команды 'notice' в коллбек-запросе. Отображает меню редактирования.

        Args:
          call (types.CallbackQuery): Объект коллбек-запроса

        Returns:
        None
        """
    await call.answer(cache_time=1)
    await call.message.edit_text('<b>🔈 Меню Уведомлений</b>', reply_markup=kb_notice_pnl)


@dp.callback_query_handler(text='applications')
async def get_applications(call: types.CallbackQuery):
    """
        Обработчик для команды 'applications' в коллбек-запросе. Отображает меню редактирования.

        Args:
          call (types.CallbackQuery): Объект коллбек-запроса

        Returns:
        None
        """
    await call.answer(cache_time=1)
    await call.message.edit_text('<b>📋 Меню Заявок</b>', reply_markup=kb_applications_pnl)


@dp.callback_query_handler(text='store')
async def get_store(call: types.CallbackQuery):
    """
        Обработчик для команды 'store' в коллбек-запросе. Отображает меню редактирования.

        Args:
          call (types.CallbackQuery): Объект коллбек-запроса

        Returns:
        None
        """
    await call.answer(cache_time=1)
    await call.message.edit_text('<b>🏪 Меню Магазин </b>', reply_markup=kb_store_pnl)


@dp.callback_query_handler(IsCallbackPrivate(), text='edit_store')
async def get_edit_menu(call: types.CallbackQuery):
    """
        Обработчик для команды 'edit_store' в коллбек-запросе. Отображает меню редактирования.

        Args:
          call (types.CallbackQuery): Объект коллбек-запроса

        Returns:
        None
        """
    await call.answer(cache_time=1)
    await call.message.edit_text('<b>✏️ Выберите действие: </b>', reply_markup=kb_edit_store_menu)


@dp.callback_query_handler(IsCallbackPrivate(), text='logs')
async def get_logs(call: types.CallbackQuery):
    """
        Обработчик для команды 'logs' в коллбек-запросе. Отображает меню редактирования.

        Args:
          call (types.CallbackQuery): Объект коллбек-запроса

        Returns:
        None
        """
    await call.answer(cache_time=1)
    await call.message.edit_text('<b>🗒 Выберите действие: </b>', reply_markup=kb_menu_logs)
