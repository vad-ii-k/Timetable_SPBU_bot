"""Sending Telegram broadcasts and handling blocked recipients."""

import asyncio
import logging

from aiogram import Bot, exceptions

from tgbot.services.db_api import db_commands as database

logger = logging.getLogger(__name__)


async def handle_forbidden(error: exceptions.TelegramForbiddenError) -> None:
    """Only mark the private recipient of a failed request, never the update's author."""
    chat_id = getattr(error.method, "chat_id", None)
    logger.warning("Telegram запретил отправку в чат %s: %s", chat_id, error.message)
    if not isinstance(chat_id, int) or chat_id <= 0:
        return
    reason = error.message.lower()
    if "bot was blocked by the user" in reason or "user is deactivated" in reason:
        try:
            await database.set_bot_blocked(chat_id)
        except Exception:
            logger.exception("Не удалось сохранить блокировку для чата %s", chat_id)


async def send_message(bot: Bot, user_id: int, text: str, disable_notification: bool = False) -> bool:
    """Retry rate-limited sends with the same notification settings."""
    while True:
        try:
            await bot.send_message(user_id, text, disable_notification=disable_notification)
            return True
        except exceptions.TelegramRetryAfter as error:
            logger.warning("Target [ID:%s]: Flood limit. Sleep %s seconds.", user_id, error.retry_after)
            await asyncio.sleep(error.retry_after)
            continue
        except exceptions.TelegramForbiddenError as err:
            await handle_forbidden(err)
        except (exceptions.TelegramNetworkError, exceptions.TelegramBadRequest) as err:
            logger.warning("Target [ID:%s]: %s", user_id, err)
        except exceptions.TelegramAPIError:
            logger.exception("Target [ID:%s]: failed", user_id)
        return False


async def broadcast(bot: Bot, users_ids: list[int], text: str, disable_notification: bool = False) -> None:
    """Send at most ten messages per second and report successful deliveries."""
    count = 0
    try:
        for user_id in users_ids:
            if await send_message(bot, user_id, text, disable_notification):
                count += 1
            await asyncio.sleep(0.1)
    finally:
        logger.info("%s/%s messages successful sent.", count, len(users_ids))
