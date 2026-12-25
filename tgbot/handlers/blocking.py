"""This module contains the code for handling chat member updates"""

from aiogram import Router
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.types import ChatMemberUpdated

from tgbot.services.db_api import db_commands as database

router = Router()


@router.my_chat_member()
async def my_chat_member_handler(update: ChatMemberUpdated):
    """
    This function handles the updates related to chat member status changes

    :param update:
    :return:
    """
    if update.chat.type != ChatType.PRIVATE:
        return
    status = update.new_chat_member.status
    if status in (ChatMemberStatus.KICKED, ChatMemberStatus.MEMBER):
        await database.set_bot_blocked(update.chat.id, status == ChatMemberStatus.KICKED)
