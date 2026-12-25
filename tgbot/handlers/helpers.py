"""Auxiliary functions for event handling"""

import asyncio
from contextlib import suppress

from aiogram.enums import ContentType
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.types import CallbackQuery, Message
from aiogram.utils.i18n import gettext as _

from tgbot.config import bot
from tgbot.keyboards.inline import create_schedule_keyboard
from tgbot.misc.cb_data import ScheduleCallbackFactory
from tgbot.services.db_api.db_models import Settings
from tgbot.services.schedule.data_classes import UserType
from tgbot.services.schedule.getting_shedule import get_week_schedule


async def send_schedule(tg_user_id: int, settings: Settings, tt_id: int, user_type: UserType) -> str:
    """Send the week and return the schedule name."""
    is_picture = settings.schedule_view_is_picture
    reply_markup = await create_schedule_keyboard(
        is_photo=is_picture, callback_data=ScheduleCallbackFactory(tt_id=tt_id, user_type=user_type)
    )
    text, photo, name = await get_week_schedule(tt_id, user_type, week_counter=0, is_picture=is_picture)
    if photo is not None:
        await bot.send_document(chat_id=tg_user_id, document=photo, caption=text, reply_markup=reply_markup)
    else:
        await bot.send_message(chat_id=tg_user_id, text=text, reply_markup=reply_markup)
    return name


async def change_message_to_loading(message: Message) -> None:
    """
    Changes the message to bootable
    :param message:
    """
    with suppress(TelegramBadRequest):
        if message.content_type == ContentType.DOCUMENT:
            await message.edit_caption(caption=_("🕒 <i>Загрузка...</i>"))
        else:
            await message.edit_text("⏳")


async def answer_callback_quietly(callback: CallbackQuery, cache_time: int = 2) -> None:
    """Ответ на callback; просроченный query игнорируем (лимит Telegram ~10 с)."""
    with suppress(TelegramAPIError):
        await callback.answer(cache_time=cache_time)


async def delete_message(message: Message, sleep_time: int = 0) -> None:
    """
    Delayed deletion of a message ignoring errors
    :param message:
    :param sleep_time: number of seconds after which the message will be deleted
    """
    await asyncio.sleep(sleep_time)
    with suppress(TelegramAPIError):
        await message.delete()
