"""Integration test for a migrated PostgreSQL database named timetable_test."""

import os
from datetime import time

import pytest
from aiogram.types import User
from sqlalchemy.exc import DataError
from sqlalchemy.ext.asyncio import async_sessionmaker

from tgbot.services.schedule.data_classes import UserType


@pytest.mark.skipif(os.getenv("DB_NAME") != "timetable_test", reason="requires a dedicated PostgreSQL database")
@pytest.mark.asyncio
async def test_schedule_subscription(monkeypatch):
    """Keep the original schedule on failure and respect settings and blocking."""
    from tgbot.services.db_api import db_commands, db_statistics
    from tgbot.services.db_api.db_models import engine

    assert engine.url.database == "timetable_test"
    db = db_commands.database
    async with engine.connect() as connection:
        await connection.begin()
        sessions = async_sessionmaker(connection, expire_on_commit=False, join_transaction_mode="create_savepoint")
        monkeypatch.setattr(db_commands, "session_factory", sessions)
        monkeypatch.setattr(db_statistics, "session_factory", sessions)

        person = User(id=5_000_000_001, first_name="Test", is_bot=False)
        user = await db.add_new_user(person)
        assert (await db.add_new_user(person)).user_id == user.user_id
        settings = await db.get_settings_by_tg_id(person.id)
        assert settings.language == "ru"
        saved = await db.update_settings(settings.settings_id, daily_summary=time(8), schedule_view_is_picture=True)
        assert saved.schedule_view_is_picture

        await db.add_new_group(30, "M-23")
        await db.set_main_schedule(person.id, 30, UserType.STUDENT, "M-23")
        await db.add_new_group(31, "M-23")
        with pytest.raises(DataError):
            await db.set_main_schedule(person.id, 50, UserType.EDUCATOR, "x" * 151)
        assert (await db.get_main_schedule(user.user_id)).timetable_id == 31

        subscriber = (person.id, UserType.STUDENT, 31)
        assert subscriber in await db.get_users_with_sign_to_summary(time(8))
        await db.set_bot_blocked(person.id)
        assert subscriber not in await db.get_users_with_sign_to_summary(time(8))
        await db.set_bot_blocked(person.id, False)
        await db.update_settings(settings.settings_id, daily_summary=None)
        assert subscriber not in await db.get_users_with_sign_to_summary(time(8))
        assert any(row.schedule_name == "M-23" for row in await db_statistics.database_statistics.get_full_statistics())
