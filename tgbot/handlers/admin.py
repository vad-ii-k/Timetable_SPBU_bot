"""
Handling admin commands
"""

from aiogram import F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandObject
from aiogram.types import FSInputFile, Message

from tgbot.config import bot
from tgbot.filters.admin import AdminFilter
from tgbot.services.broadcaster import broadcast
from tgbot.services.db_api import db_statistics
from tgbot.services.statistics import writing_statistics_to_csv

admin_router = Router()
admin_router.message.filter(F.chat.type == ChatType.PRIVATE, AdminFilter())


@admin_router.message(Command("broadcast"))
async def broadcast_news(message: Message, command: CommandObject):
    """
    Command for sending out news to all users, available only to admins
    :param message: */broadcast news*
    """
    if not command.args:
        await message.answer("Использование: /broadcast текст рассылки")
        return
    tg_ids = await db_statistics.get_tg_ids_of_users()
    await broadcast(bot, users_ids=tg_ids, text=command.args, disable_notification=True)


@admin_router.message(Command("statistics"))
async def get_statistics(message: Message):
    """
    Command to get bot statistics in csv format, available only to admins
    :param message: */statistics*
    """
    full_statistics = await db_statistics.get_full_statistics()
    await writing_statistics_to_csv(full_statistics)

    number_of_users = await db_statistics.get_number_of_users()
    basic_statistics = f"📈 Количество пользователей: {number_of_users}\n"

    number_of_users_with_main_schedule = sum(user.schedule_name is not None for user in full_statistics)
    basic_statistics += f"💌 С основным расписанием: {number_of_users_with_main_schedule}\n"

    number_of_users_with_daily_summary = sum(user.daily_summary is not None for user in full_statistics)
    basic_statistics += f"🔔 С уведомлениями: {number_of_users_with_daily_summary}\n"

    number_of_blocked = sum(user.is_bot_blocked for user in full_statistics)
    basic_statistics += f"🛑 Заблокировали бота: {number_of_blocked}\n"

    number_of_educators = sum(not user.is_student and user.is_student is not None for user in full_statistics)
    basic_statistics += f"👨🏻‍🏫 Количество преподавателей: {number_of_educators}\n"

    await message.answer_document(document=FSInputFile("data/statistics.csv"), caption=basic_statistics)
