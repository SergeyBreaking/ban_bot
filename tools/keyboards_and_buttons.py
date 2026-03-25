from datetime import datetime

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, KeyboardButton, ReplyKeyboardMarkup, \
    KeyboardButtonRequestUser


async def ban_list_kb(ban_list, page, all_size):
    keyboard = InlineKeyboardMarkup(3)
    keyboard.row(*[InlineKeyboardButton(text=alias, callback_data='#') for alias in ['Username', 'ID', 'Причина']])
    buttons = [
        InlineKeyboardButton(text=getattr(user, data, None) if getattr(user, data, None) else '-', callback_data='#')
        if data != 'descr'
        else InlineKeyboardButton(text='Причина', callback_data=f'abuser_bot_menu_ban_list_{getattr(user, "id")}_descr')
        for user
        in ban_list
        for data
        in ['name', 'user_id', 'descr']
    ]
    keyboard.add(*buttons)
    keyboard.row(*(await page_switch_buttons(int(page), all_size)))
    return keyboard

async def descr_for_ban_user(user_id):
    keyboard = InlineKeyboardMarkup(2)
    keyboard.add(
        InlineKeyboardButton(text='Да', callback_data=f'abuser_bot_add_descr_{user_id}'),
        InlineKeyboardButton(text='Нет', callback_data=f'abuser_bot_add_descr_null'),
    )
    return keyboard


async def add_rows_keyboard(current_user=None, keyboard: InlineKeyboardMarkup = None, buttons_names: list = None,
                            reply=False):
    if buttons_names is None:
        buttons_names = []
    if keyboard is None:
        if reply:
            keyboard = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
        else:
            keyboard = InlineKeyboardMarkup()
    if current_user and current_user.role:
        buttons_names.extend(['management'])
    for name in buttons_names:
        keyboard.row(all_buttons[name])
    return keyboard


async def page_switch_buttons(current_page_num: int, all_pages_num: int):
    page_buttons = all_buttons['page_buttons'].copy()
    page_buttons['next_page'].callback_data = f'abuser_bot_menu_ban_list_{str(current_page_num + 1)}'
    page_buttons['preview_page'].callback_data = f'abuser_bot_menu_ban_list_{str(current_page_num - 1)}'
    page_buttons['current_page'].text = f'{current_page_num + 1}/{all_pages_num}'
    page_buttons['current_page'].callback_data = '#'
    if current_page_num == 0:
        if all_pages_num == 1:
            return [page_buttons['current_page']]
        return [page_buttons['current_page'], page_buttons['next_page']]
    elif current_page_num == all_pages_num - 1:
        return [page_buttons['preview_page'], page_buttons['current_page']]
    else:
        return [page_buttons['preview_page'], page_buttons['current_page'], page_buttons['next_page']]


all_buttons = {

    'page_buttons': {
        'next_page': InlineKeyboardButton('➡️', callback_data=''),
        'preview_page': InlineKeyboardButton('⬅️', callback_data=''),
        'current_page': InlineKeyboardButton('', callback_data='')
    },
    'back': InlineKeyboardButton('Назад', callback_data='back'),
    'cancel': InlineKeyboardButton('Отмена', callback_data='cancel'),

    # 'phone': KeyboardButton(text='ok', request_contact=True),

}
