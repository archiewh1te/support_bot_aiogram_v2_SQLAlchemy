from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


# Клавиатура запроса снятия бана
kb_req_unban = InlineKeyboardMarkup(row_width=1)
btn_unban = InlineKeyboardButton(text='🔓 Снять бан', callback_data='request_unblock')
kb_req_unban.add(btn_unban)