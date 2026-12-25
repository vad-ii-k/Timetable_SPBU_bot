"""Integration test for a migrated PostgreSQL database named timetable_test."""

import os
from datetime import time

import pytest
from aiogram.types import User
from aiogram.utils.i18n import I18n
from sqlalchemy import func, select
from sqlalchemy.exc import DataError
from sqlalchemy.ext.asyncio import async_sessionmaker

from tgbot.services.schedule.data_classes import UserType


@pytest.mark.skipif(os.getenv("DB_NAME") != "timetable_test", reason="requires a dedicated PostgreSQL database")
@pytest.mark.asyncio(loop_scope="module")
@pytest.mark.parametrize("legacy_schema", [False, True], ids=["alembic", "legacy"])
async def test_schedule_subscription(monkeypatch, legacy_schema):
    """Keep the original schedule on failure and respect settings and blocking."""
    from tgbot.middlewares.language_18n import LanguageI18nMiddleware
    from tgbot.services.db_api import db_commands as db, db_statistics
    from tgbot.services.db_api.db_models import Settings, User as DbUser, engine

    assert engine.url.database == "timetable_test"
    async with engine.connect() as connection:
        await connection.begin()
        if legacy_schema:
            # The original tables predate Alembic. These changes roll back with the test.
            await connection.exec_driver_sql(
                'ALTER TABLE "user" ALTER start_date DROP DEFAULT, ALTER start_date DROP NOT NULL'
            )
            await connection.exec_driver_sql(
                "ALTER TABLE settings ALTER schedule_view_is_picture DROP DEFAULT, "
                "ALTER schedule_view_is_picture DROP NOT NULL"
            )
        sessions = async_sessionmaker(connection, expire_on_commit=False, join_transaction_mode="create_savepoint")
        monkeypatch.setattr(db, "session_factory", sessions)
        monkeypatch.setattr(db_statistics, "session_factory", sessions)

        person = User(id=5_000_000_001, first_name="Test", is_bot=False)
        middleware = LanguageI18nMiddleware(I18n(path="tgbot/locales", default_locale="ru"))
        data = {"event_from_user": person}
        assert await middleware.get_locale(person, data) == "ru"
        settings = data["settings"]
        start_date = await connection.scalar(select(DbUser.start_date).where(DbUser.user_id == settings.user_id))
        assert start_date == await connection.scalar(select(func.current_date()))
        assert settings.schedule_view_is_picture is False
        assert (await db.get_or_create_settings(person)).settings_id == settings.settings_id
        saved = await db.update_settings(settings.settings_id, daily_summary=time(8), schedule_view_is_picture=True)
        assert saved.schedule_view_is_picture

        await db.add_new_group(30, "M-23")
        await db.set_main_schedule(settings.user_id, 30, UserType.STUDENT, "M-23")
        await db.add_new_group(31, "M-23")
        with pytest.raises(DataError):
            await db.set_main_schedule(settings.user_id, 50, UserType.EDUCATOR, "x" * 151)
        assert (await db.get_main_schedule(settings.user_id)).timetable_id == 31

        subscriber = (person.id, UserType.STUDENT, 31)
        assert subscriber in await db.get_users_with_sign_to_summary(time(8))
        await db.set_bot_blocked(person.id)
        assert subscriber not in await db.get_users_with_sign_to_summary(time(8))
        assert person.id not in await db_statistics.get_tg_ids_of_users()
        await db.set_bot_blocked(person.id, False)
        await db.update_settings(settings.settings_id, daily_summary=None)
        assert subscriber not in await db.get_users_with_sign_to_summary(time(8))
        assert any(row.schedule_name == "M-23" for row in await db_statistics.get_full_statistics())

        # A duplicate with settings must not hide a missing row for the original user.
        async with sessions.begin() as session:
            duplicate = DbUser(tg_id=person.id, full_name="Duplicate")
            session.add(duplicate)
            await session.flush()
            ids = list(await session.scalars(select(DbUser.user_id).where(DbUser.tg_id == person.id)))
            await session.delete(settings)
            session.add(Settings(user_id=ids[1], language="en"))
        assert (await db_statistics.get_tg_ids_of_users()).count(person.id) == 1
        assert await db.get_settings_by_tg_id(person.id) is None
        restored = await db.get_or_create_settings(person)
        assert restored.user_id == ids[0]
        assert restored.schedule_view_is_picture is False
