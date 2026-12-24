"""Database operations for the bot."""

from datetime import time

from aiogram import types
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert

from tgbot.services.db_api.db_models import Group, MainScheduleInfo, Settings, User, session_factory
from tgbot.services.schedule.data_classes import UserType


async def get_or_create_settings(tg_user: types.User) -> Settings:
    """Load settings once per update, registering the user if needed."""
    settings = await get_settings_by_tg_id(tg_user.id)
    if settings is not None:
        return settings

    async with session_factory.begin() as session:
        # Neither tg_id nor settings.user_id is unique. Recheck after taking the lock.
        await session.execute(select(func.pg_advisory_xact_lock(tg_user.id)))
        user = await session.scalar(select(User).where(User.tg_id == tg_user.id).limit(1))
        if user is None:
            user = User(tg_id=tg_user.id, full_name=tg_user.full_name, username=tg_user.username)
            session.add(user)
            await session.flush()
        else:
            settings = await session.scalar(select(Settings).where(Settings.user_id == user.user_id).limit(1))
            if settings is not None:
                return settings

        language = "ru" if not tg_user.language_code or tg_user.language_code == "ru" else "en"
        settings = Settings(user_id=user.user_id, language=language)
        session.add(settings)
        return settings


async def set_bot_blocked(tg_user_id: int, blocked: bool = True) -> None:
    """Record whether the user has blocked the bot."""
    async with session_factory.begin() as session:
        await session.execute(update(User).where(User.tg_id == tg_user_id).values(is_bot_blocked=blocked))


async def get_settings_by_tg_id(tg_user_id: int) -> Settings | None:
    """Resolve the user first, as in GINO, since some Telegram IDs have duplicate rows."""
    user_id = select(User.user_id).where(User.tg_id == tg_user_id).limit(1).scalar_subquery()
    async with session_factory() as session:
        return await session.scalar(select(Settings).where(Settings.user_id == user_id).limit(1))


async def update_settings(settings_id: int, **values) -> Settings:
    """Return the saved values for the settings keyboard."""
    statement = update(Settings).where(Settings.settings_id == settings_id).values(**values).returning(Settings)
    async with session_factory.begin() as session:
        return (await session.scalars(statement)).one()


async def add_new_group(group_tt_id: int, group_name: str) -> None:
    """Keep student subscriptions when a group receives a new timetable ID."""
    async with session_factory.begin() as session:
        existing = select(Group.group_id).where(Group.tt_id == group_tt_id).limit(1)
        if await session.scalar(existing) is not None:
            return
        group = await session.scalar(select(Group).where(Group.name == group_name).limit(1))
        if group is None:
            session.add(Group(tt_id=group_tt_id, name=group_name))
            return

        await session.execute(
            update(MainScheduleInfo)
            .where(MainScheduleInfo.user_type_is_student, MainScheduleInfo.timetable_id == group.tt_id)
            .values(timetable_id=group_tt_id)
        )
        group.tt_id = group_tt_id


async def get_groups_by_name(group_name: str) -> list[Group]:
    """Search groups by part of their name."""
    statement = select(Group).where(func.lower(Group.name).contains(group_name.lower())).order_by(Group.name)
    async with session_factory() as session:
        return list(await session.scalars(statement))


async def set_main_schedule(user_id: int, tt_id: int, user_type: UserType, schedule_name: str) -> None:
    """Insert or replace a user's main schedule atomically."""
    values = {"timetable_id": tt_id, "user_type_is_student": user_type == UserType.STUDENT, "name": schedule_name}
    statement = insert(MainScheduleInfo).values(user_id=user_id, **values)
    async with session_factory.begin() as session:
        await session.execute(statement.on_conflict_do_update(index_elements=[MainScheduleInfo.user_id], set_=values))


async def get_main_schedule(user_id: int) -> MainScheduleInfo | None:
    """Find the main schedule by internal user ID."""
    async with session_factory() as session:
        return await session.get(MainScheduleInfo, user_id)


async def get_users_with_sign_to_summary(current_time: time) -> list[tuple[int, UserType, int]]:
    """Find unblocked subscribers with a schedule for the current time."""
    subscribers = select(Settings.user_id).where(Settings.daily_summary == current_time)
    statement = (
        select(User.tg_id, MainScheduleInfo.user_type_is_student, MainScheduleInfo.timetable_id)
        .join(MainScheduleInfo)
        .where(User.is_bot_blocked.is_(False), User.user_id.in_(subscribers))
    )
    async with session_factory() as session:
        return [
            (tg_id, UserType.STUDENT if is_student else UserType.EDUCATOR, tt_id)
            for tg_id, is_student, tt_id in await session.execute(statement)
        ]
