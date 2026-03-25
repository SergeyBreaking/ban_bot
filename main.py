import json
from datetime import datetime, timedelta
import requests
import logging
import asyncio
from aiogram import Bot, Dispatcher, types, executor
from aiogram.dispatcher import FSMContext
from aiogram.types import Message, InputFile, InputMedia, InlineKeyboardMarkup, InlineKeyboardButton
import time
from lib.db import *
from config.main import *
import hashlib
import math
from lib.functions import *
from tools.keyboards_and_buttons import ban_list_kb, add_rows_keyboard, descr_for_ban_user

logging.basicConfig(level=logging.INFO)
bot = Bot(token=k_config['BOT_TOKEN'])
dp = Dispatcher(bot)
storage = {}

async def set_bot_menu(dp: Bot):
    await bot.set_my_commands(
        commands=[
            types.BotCommand(command='start', description='⚙️ Запуск / Перезапуск бота.'),
        ],
        scope=types.BotCommandScopeAllPrivateChats(type='all_private_chats'),
    )

def show_b_main():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(text="Администраторы", callback_data=f'abuser_bot_menu_admins'))
    markup.add(InlineKeyboardButton(text="Список в бане", callback_data=f'abuser_bot_menu_ban_list'))
    markup.add(InlineKeyboardButton(text="Снять бан", callback_data=f'abuser_bot_unblock_user'),
               InlineKeyboardButton(text="Выдать бан", callback_data=f'abuser_bot_block_user'))
    return markup

def back_to(value):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(text="Назад", callback_data=value))
    return markup

def show_b_admins():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(text="Отобразить администраторов", callback_data=f'abuser_bot_show_admins'))
    markup.add(InlineKeyboardButton(text="Удалить админа", callback_data=f'abuser_bot_remove_admin'),
               InlineKeyboardButton(text="Назначить админа", callback_data=f'abuser_bot_add_admin'))
    markup.add(InlineKeyboardButton(text="Назад", callback_data=f'abuser_bot_main_menu'))
    return markup


@dp.callback_query_handler(lambda c: c.data.startswith('abuser_bot_'), state='*')
async def handle_subs_b_callback(callback_query: types.CallbackQuery):
    await types.ChatActions.typing()
    button_data = callback_query.data
    user_id = callback_query.from_user.id
    username = callback_query.from_user.username
    chat_id = callback_query.message.chat.id
    message_id = callback_query.message.message_id
    with session_scope() as session:
        user = UsersModel.get_user(username, str(user_id))
        UsersModel.set_field(user['id'], 'user_etap', '')
        if int(user['is_admin']) == 0:
            return
        if button_data =="abuser_bot_main_menu":
            # await bot.send_message(chat_id=chat_id, text='Выберите действие', reply_markup=show_b_main())
            UsersModel.set_field(user['id'], 'user_etap', '')
            storage.update({user['id']: None})
            await callback_query.message.edit_text(text='Выберите действие', reply_markup=show_b_main())
        elif button_data =="abuser_bot_menu_admins":
            # await bot.send_message(chat_id=chat_id, text='Выберите действие', reply_markup=show_b_admins())
            await callback_query.message.edit_text(text='Выберите действие', reply_markup=show_b_admins())
        elif 'abuser_bot_add_descr' in button_data:
            user_id = button_data.split('_')[-1]
            if user_id.isdigit():
                UsersModel.set_field(user['id'], 'user_etap', f'add_descr_{user_id}')
                await callback_query.message.edit_text(text='Коротко опишите причину блокировки', reply_markup=None)
            else:
                await callback_query.message.edit_text(text='Выберите действие', reply_markup=show_b_main())

        elif "abuser_bot_menu_ban_list" in button_data:
            count_rows = 10
            page = button_data.split('_')[-1]
            bans_all = UsersBannedModel.get_all_banned_users()
            per_page = 5
            bans_all = bans_all[per_page + 1:]

            if page == 'descr':
                user_id = button_data.split('_')[-2]
                descr = ''.join(user.descr for user in bans_all if user.id == int(user_id))
                return await callback_query.answer(text=descr, show_alert=True)
            if 'search' in button_data:
                bans_all = [
                    user
                    for user
                    in bans_all
                    if any([True for col in [user.name.lower(), user.user_id, user.descr.lower()] if page.lower() in col])
                ]

            if bans_all:
                UsersModel.set_field(user['id'], 'user_etap', 'ban_list')
                storage.update({user['id']: callback_query})
                if 'search' in button_data or not page.isdigit():
                    page = 0
                bans = bans_all[int(page) * count_rows: int(page) * count_rows + count_rows]

                message_text = (
                    'Для поиска отправьте значние по которому хотите произвести поиск'
                    '\n<i>(поиск осуществляется по всем столбцам)</i>'
                    '\n\nCписок забанненых пользователей:\n'
                )
                all_pages = len(bans_all) if isinstance(len(bans_all) / count_rows, int) else len(bans_all) // count_rows + 1
                keyboard = await ban_list_kb(bans, page, all_pages)
                if 'search' in button_data:
                    keyboard.row(InlineKeyboardButton(text="Отмена", callback_data="abuser_bot_menu_ban_list"))
                keyboard.row(InlineKeyboardButton(text="Назад", callback_data="abuser_bot_main_menu"))
                # for i, ban in enumerate(bans):
                #     message_text += ban.name + ' ('+ban.user_id+') '
                #     if i >= per_page:
                #         message_text += '\n'
                #         i = 0
            else:
                if 'search' in button_data:
                    message_text = 'Записей не найдено'
                else:
                    message_text = 'Cписок забанненых пользователей пуст'
                keyboard = back_to("abuser_bot_main_menu")
            await callback_query.message.edit_text(text=message_text, reply_markup=keyboard, parse_mode='HTML')
            # await bot.send_message(chat_id=chat_id, text=message_text, reply_markup=keyboard)
        elif button_data == "abuser_bot_unblock_user":
            UsersModel.set_field(user['id'], 'user_etap', 'delete_ban')
            # await bot.send_message(chat_id=chat_id, text='Введите ник пользователя или его ID', reply_markup=back_to("abuser_bot_main_menu"))
            await callback_query.message.edit_text(text='Введите ник пользователя или его ID', reply_markup=back_to("abuser_bot_main_menu"))
        elif button_data == "abuser_bot_block_user":
            UsersModel.set_field(user['id'], 'user_etap', 'add_ban')
            # await bot.send_message(chat_id=chat_id, text='Введите ник пользователя или его ID', reply_markup=back_to("abuser_bot_main_menu"))
            await callback_query.message.edit_text(text='Введите ник пользователя или его ID',
                                                   reply_markup=back_to("abuser_bot_main_menu"))
        elif button_data == "abuser_bot_show_admins":
            admins = UsersModel.get_admins(session)
            if admins:
                message_text = 'Админы:'
                for admin in admins:
                    message_text += '\n' + admin.name
            else:
                message_text = 'Администраторы отсутствуют'

            # await bot.send_message(chat_id=chat_id, text=message_text, reply_markup=back_to("abuser_bot_menu_admins"))
            await callback_query.message.edit_text(text=message_text, reply_markup=back_to("abuser_bot_menu_admins"))
        elif button_data == "abuser_bot_remove_admin":
            UsersModel.set_field(user['id'], 'user_etap', 'delete_admin')
            # await bot.send_message(chat_id=chat_id, text='Введите ник пользователя', reply_markup=back_to("abuser_bot_menu_admins"))
            await callback_query.message.edit_text(text='Введите ник пользователя', reply_markup=back_to("abuser_bot_menu_admins"))
        elif button_data == "abuser_bot_add_admin":
            UsersModel.set_field(user['id'], 'user_etap', 'add_admin')
            # await bot.send_message(chat_id=chat_id, text='Введите ник пользователя', reply_markup=back_to("abuser_bot_menu_admins"))
            await callback_query.message.edit_text(text='Введите ник пользователя', reply_markup=back_to("abuser_bot_menu_admins"))


@dp.message_handler()
async def echo_message(message: Message):
    with session_scope() as session:
        print(1)
        user = UsersBannedModel.get_name_id_user(session, str(message.from_user.username))
        if not user:
            user = UsersBannedModel.get_name_id_user(session, str(message.from_user.id))

        if not user:
            pass
        else:
            session.query(UsersBannedModel).filter_by(id=user.id).update({
                'user_id': str(message.from_user.id),
                'name': str(message.from_user.username)
            })
            session.commit()

            chat_ids = json.loads(user.chat_ids)
            ban_exsist = 0

            for chat_id in chat_ids['ban_chats']:
                if int(chat_id) == message.chat.id:
                    ban_exsist = 1

            if int(user.is_banned) == 1:
                if int(ban_exsist) == 0:
                    print(int(message.chat.id))
                    ban_status = await bot.ban_chat_member(
                        chat_id=int(message.chat.id),
                        user_id=int(message.from_user.id)
                    )
                    print(ban_status)
                    msg = await bot.send_message(k_config['CHANNEL_FEEDBACK_ID'],
                                           f"{message.from_user.full_name} Отправился в бан в чате " + str(message.chat.id) + "!")
                    change_status_in_bot(False, str(message.from_user.id))
                    chat_ids['ban_chats'].append(int(message.chat.id))
                    # await asyncio.sleep(3)
                    # await msg.delete()

                # await bot.delete_message(chat_id=message.chat.id, message_id=message.message_id)

            session.query(UsersBannedModel).filter_by(id=user.id).update({
                'chat_ids': json.dumps(chat_ids, ensure_ascii=False)
            })
            session.commit()

        user = UsersModel.get_user(message.from_user.username, str(message.from_user.id))
        if message.from_user.id == message.chat.id:
            if int(user['is_admin']) == 1:

                if message.text == '/start' or message.text == 'k_end':
                    UsersModel.set_field(user['id'], 'user_etap', '')
                    await message.answer(text='Выберите действие', reply_markup=show_b_main())
                    for i in range(10):
                        try:
                            msg_id = message.message_id - i
                            if msg_id != message.message_id:
                                await bot.delete_message(message.chat.id, msg_id)
                        except:
                            pass

                    return ''

                if UsersModel.get_field(user['id'], 'user_etap') == 'add_admin':
                    result = message.text.replace('@', '')
                    user_add = session.query(UsersModel).filter(or_(UsersModel.user_id == str(result), UsersModel.name == str(result))).first()
                    if not user_add:
                        msg = await message.answer(text='Пользователь не найден в нашей базе', reply_markup=back_to("abuser_bot_main_menu"))
                        # return ''
                    else:
                        UsersModel.change_user_status(session, result, 1)
                        UsersModel.set_field(user['id'], 'user_etap', '')
                        msg = await message.answer(text='Пользователь назначен администратором', reply_markup=show_b_admins())
                    for i in range(5):
                        try:
                            msg_id = message.message_id - i
                            if msg_id != msg.message_id:
                                await bot.delete_message(message.chat.id, msg_id)
                        except:
                            pass
                    return ''

                if UsersModel.get_field(user['id'], 'user_etap') == 'delete_admin':
                    result = message.text.replace('@', '')
                    user_add = session.query(UsersModel).filter(or_(UsersModel.user_id == str(result), UsersModel.name == str(result))).first()
                    if not user_add:
                        msg = await message.answer(text='Пользователь не найден в нашей базе', reply_markup=back_to("abuser_bot_main_menu"))
                        # return ''
                    else:
                        UsersModel.change_user_status(session, result, 0)
                        UsersModel.set_field(user['id'], 'user_etap', '')
                        msg = await message.answer(text='Пользователь удалён из администраторов', reply_markup=show_b_admins())
                    for i in range(5):
                        try:
                            msg_id = message.message_id - i
                            if msg_id != msg.message_id:
                                await bot.delete_message(message.chat.id, msg_id)
                        except:
                            pass
                    return ''
                if UsersModel.get_field(user['id'], 'user_etap') == 'ban_list':
                    search = message.text.strip().lower().replace('@', '')
                    call: types.CallbackQuery = storage[user['id']]
                    call.data = f'abuser_bot_menu_ban_list_search_{search}'
                    await handle_subs_b_callback(call)
                    await message.delete()
                    return ''

                if UsersModel.get_field(user['id'], 'user_etap') == 'add_ban':
                    result = message.text.replace('@', '')
                    user_add = UsersBannedModel.add_user(session, result)
                    if not user_add:
                        msg = await bot.send_message(chat_id=message.chat.id, text='Пользователь не найден в нашей базе')
                        await asyncio.sleep(3)
                        await msg.delete()
                        return ''


                    UsersModel.set_field(user['id'], 'user_etap', '')
                    msg = await bot.send_message(
                        chat_id=message.chat.id,
                        text='Пользователь забанен!\nЖелаете указать причину?',
                        reply_markup=await descr_for_ban_user(user_add.id)
                    )
                    for i in range(5):
                        try:
                            msg_id = message.message_id - i
                            if msg_id != msg.message_id:
                                await bot.delete_message(message.chat.id, msg_id)
                        except:
                            pass
                    return ''
                if 'add_descr' in UsersModel.get_field(user['id'], 'user_etap'):
                    user_id = UsersModel.get_field(user['id'], 'user_etap').split('_')[-1]
                    UsersBannedModel.upd_ban_user_descr(session, user_id, message.text)
                    UsersModel.set_field(user['id'], 'user_etap', '')
                    msg = await message.answer(
                        # chat_id=message.chat.id,
                        text='Причина блокировки записана',
                        reply_markup=show_b_main()
                    )
                    for i in range(5):
                        try:
                            msg_id = message.message_id - i
                            if msg_id != msg.message_id:
                                await bot.delete_message(message.chat.id, msg_id)
                        except:
                            pass

                    return ''

                if UsersModel.get_field(user['id'], 'user_etap') == 'delete_ban':
                    result = message.text.replace('@', '')
                    user_add = UsersBannedModel.unban_user(session, result)
                    if not user_add:
                        msg = await bot.send_message(chat_id=message.chat.id, text='Пользователь не найден в нашей базе')
                        await asyncio.sleep(3)
                        await msg.delete()
                        return ''

                    chat_ids = json.loads(user_add.chat_ids)

                    for index, chat_id in enumerate(chat_ids['ban_chats']):
                        try:
                            ban_status = await bot.unban_chat_member(
                                chat_id=int(chat_id),
                                user_id=int(user_add.user_id)
                            )
                            chat_ids['ban_chats'].pop(index)
                        except Exception as e:
                            logging.warning(f"Ошибка разблокировки пользователя: {e}")

                    session.query(UsersBannedModel).filter_by(id=user_add.id).update({
                        'chat_ids': json.dumps(chat_ids, ensure_ascii=False)
                    })
                    session.commit()
                    change_status_in_bot(False, str(user_add.user_id))

                    UsersModel.set_field(user['id'], 'user_etap', '')
                    # try:
                    #     await message.edit_text(text='С пользователя снят бан!', reply_markup=show_b_main())
                    # except:
                    msg = await bot.send_message(chat_id=message.chat.id, text='С пользователя снят бан!',
                                           reply_markup=show_b_main())
                    for i in range(5):
                        try:
                            msg_id = message.message_id - i
                            if msg_id != msg.message_id:
                                await bot.delete_message(message.chat.id, msg_id)
                        except:
                            pass
                    return ''


def change_status_in_bot(status, user_tg_id):
    import psycopg2
    return_status = True
    try:
        connection = psycopg2.connect(
            user='kramer',
            password='GrenZX123456',
            host='80.89.239.246',
            port='5432',
            database='spartac_shop'
        )
        cursor = connection.cursor()

        cursor.execute(f"""UPDATE users SET blocked = '{status}' WHERE user_tg_id = '{user_tg_id}'""")
        connection.commit()
    except (Exception, psycopg2.Error) as error:
        return_status = False
        print("Ошибка при работе с PostgreSQL:", error)
    finally:
        if connection:
            cursor.close()
            connection.close()

    try:
        connection = psycopg2.connect(
            user='wheel',
            password='sgsw5s4h45u45$H%$H#J',
            host='80.89.239.246',
            port='5434',
            database='wheel'
        )
        cursor = connection.cursor()

        cursor.execute(f"""UPDATE users SET blocked = '{status}' WHERE user_id = '{str(user_tg_id)}'""")
        connection.commit()
    except (Exception, psycopg2.Error) as error:
        return_status = False
        print("Ошибка при работе с PostgreSQL:", error)
    finally:
        if connection:
            cursor.close()
            connection.close()

    return return_status


if __name__ == '__main__':
    executor.start_polling(dp, on_startup=set_bot_menu, skip_updates=True)