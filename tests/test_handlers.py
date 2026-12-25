"""Telegram regressions with a test configuration and no outgoing requests."""

import os
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.methods import SendMessage
from aiogram.types import CallbackQuery, ErrorEvent, Message, Update
from aiogram.utils.i18n import I18n
from environs import Env

from tgbot.services.schedule.data_classes import UserType

pytestmark = pytest.mark.asyncio


@pytest.fixture(autouse=True)
def handler_config(monkeypatch):
    """Import handlers without loading local credentials or replacing the integration test database."""
    monkeypatch.setattr(Env, "read_env", lambda *args: None)
    defaults = {
        "BOT_TOKEN": "1234:test",
        "ADMINS": "42",
        "DB_HOST": "localhost",
        "DB_PORT": "5432",
        "DB_NAME": "test",
        "DB_USER": "test",
        "DB_PASS": "test",
        "ARE_GROUPS_COLLECTED": "true",
        "REDIS_HOST": "localhost",
        "REDIS_PORT": "6379",
        "REDIS_PASSWORD": "test",
        "PROXY_LOGIN": "test",
        "PROXY_PASSWORD": "test",
        "PROXY_IPS": "127.0.0.1:8000",
    }
    for key, value in defaults.items():
        if key not in os.environ:
            monkeypatch.setenv(key, value)


async def test_blocking_only_affects_private_recipient(monkeypatch):
    from tgbot.handlers import blocking, errors
    from tgbot.services.db_api import db_commands

    blocked = AsyncMock()
    monkeypatch.setattr(db_commands, "set_bot_blocked", blocked)
    group = Message(message_id=1, date=1, chat={"type": "supergroup", "id": -4})
    for status in ("kicked", "member"):
        await blocking.my_chat_member_handler(
            SimpleNamespace(chat=group.chat, new_chat_member=SimpleNamespace(status=status))
        )
    update = Update(update_id=1, message=group)
    for recipient, reason in [
        (-4, "bot was blocked by the user"),
        (8, "bot can't initiate conversation"),
        (9, "bot was blocked by the user"),
    ]:
        error = TelegramForbiddenError(method=SendMessage(chat_id=recipient, text="test"), message=reason)
        await errors.errors_handler(ErrorEvent(update=update, exception=error))
    blocked.assert_awaited_once_with(9)
    for status, expected in [("kicked", True), ("member", False)]:
        private = SimpleNamespace(type="private", id=9)
        await blocking.my_chat_member_handler(
            SimpleNamespace(chat=private, new_chat_member=SimpleNamespace(status=status))
        )
        blocked.assert_awaited_with(9, expected)


async def test_admin_commands_are_private(monkeypatch):
    from tgbot.filters import admin
    from tgbot.handlers.admin import admin_router

    monkeypatch.setattr(admin, "app_config", SimpleNamespace(tg_bot=SimpleNamespace(admin_ids=[42])))
    for chat_type in ("group", "supergroup", "private"):
        message = Message(
            message_id=1,
            date=1,
            chat={"id": 42, "type": chat_type},
            from_user={"id": 42, "first_name": "Admin", "is_bot": False},
        )
        allowed, _ = await admin_router.message.check_root_filters(message)
        assert allowed == (chat_type == "private")


async def test_quiet_broadcast_retry():
    from tgbot.services import broadcaster

    bot = AsyncMock()
    retry = TelegramRetryAfter(method=SendMessage(chat_id=1, text="test"), message="slow down", retry_after=0)
    bot.send_message.side_effect = [retry, retry, True]
    assert await broadcaster.send_message(bot, 1, "test", disable_notification=True)
    assert bot.send_message.await_count == 3
    bot.send_message.assert_awaited_with(1, "test", disable_notification=True)


@pytest.mark.parametrize("as_document", [True, False])
async def test_navigation_keeps_format_until_toggled(monkeypatch, as_document):
    from tgbot.handlers import schedule
    from tgbot.misc.cb_data import ScheduleCallbackFactory

    content = (
        {"document": {"file_id": "1", "file_unique_id": "1"}, "caption": "Week"} if as_document else {"text": "Week"}
    )
    callback = CallbackQuery(
        id="1",
        chat_instance="1",
        from_user={"id": 42, "first_name": "Student", "is_bot": False},
        message=Message(message_id=1, date=1, chat={"id": 42, "type": "private"}, **content),
    )
    replace = AsyncMock()
    monkeypatch.setattr(schedule, "_replace_schedule", replace)
    data = ScheduleCallbackFactory(tt_id=45, user_type=UserType.STUDENT)
    for button, day, week in [("2-2", None, 1), ("1-1", -1, None), ("3-1", -1, None)]:
        data.button = button
        event = callback.model_copy(update={"data": data.pack()})
        await schedule.router.propagate_event("callback_query", event)
        replace.assert_awaited_once()
        data = replace.await_args.args[1]
        assert (data.day_counter, data.week_counter) == (day, week)
        assert replace.await_args.kwargs["is_picture"] == (not as_document if button == "3-1" else as_document)
        replace.reset_mock()


async def test_broadcast_continues_if_recording_block_fails(monkeypatch, caplog):
    from tgbot.services import broadcaster

    bot = AsyncMock()
    blocked = TelegramForbiddenError(method=SendMessage(chat_id=1, text="news"), message="bot was blocked by the user")
    bot.send_message.side_effect = [blocked, True]
    monkeypatch.setattr(broadcaster.database, "set_bot_blocked", AsyncMock(side_effect=ConnectionError("offline")))
    await broadcaster.broadcast(bot, [1, 2], "news")
    assert "offline" in caplog.text
    bot.send_message.assert_awaited_with(2, "news", disable_notification=False)


async def test_subscription_uses_the_clicked_offer_once(monkeypatch, tmp_path):
    from tgbot.handlers import searching
    from tgbot.misc.cb_data import ScheduleSubscriptionCallbackFactory

    offers = {}
    redis = AsyncMock()
    redis.set.side_effect = lambda key, value, ex: offers.update({key: value})
    redis.getdel.side_effect = lambda key: offers.pop(key, None)
    save = AsyncMock()
    monkeypatch.setattr(searching.database, "set_main_schedule", save)
    monkeypatch.setattr(searching, "bot", AsyncMock())
    monkeypatch.setattr(searching, "delete_message", AsyncMock())
    callback = AsyncMock()
    callback.from_user.id = 42
    callback.message.message_id = 1
    with I18n(path=tmp_path, default_locale="ru").context():
        for msg_id, name in [(1, "A"), (2, "B")]:
            searching.bot.send_message.return_value = SimpleNamespace(message_id=msg_id)
            await searching.send_subscription_question(redis, 42, msg_id, UserType.STUDENT, name)
        for _ in range(2):
            await searching.schedule_subscription_callback(
                callback, ScheduleSubscriptionCallbackFactory(answer=True), redis, SimpleNamespace(user_id=7)
            )
    save.assert_awaited_once_with(user_id=7, tt_id=1, user_type=UserType.STUDENT, schedule_name="A")
    assert len(offers) == 1
