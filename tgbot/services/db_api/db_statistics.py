"""Database queries for administration and statistics."""

from sqlalchemy import func, select

from tgbot.services.db_api.db_models import MainScheduleInfo, Settings, User, session_factory
from tgbot.services.statistics import UserStatistics


class DBStatistics:
    """Commands for getting statistics from the database."""

    @staticmethod
    async def get_tg_ids_of_users() -> list[int]:
        """Get Telegram IDs of all bot users."""
        async with session_factory() as session:
            return list(await session.scalars(select(User.tg_id)))

    @staticmethod
    async def get_number_of_users() -> int:
        """Count registered users."""
        async with session_factory() as session:
            return await session.scalar(select(func.count(User.user_id)))

    @staticmethod
    async def get_full_statistics() -> list[UserStatistics]:
        """Include users who have not chosen a main schedule yet."""
        statement = (
            select(
                User.username,
                User.start_date,
                MainScheduleInfo.user_type_is_student.label("is_student"),
                MainScheduleInfo.name.label("schedule_name"),
                Settings.daily_summary,
                Settings.schedule_view_is_picture,
                Settings.language,
                User.is_bot_blocked,
            )
            .select_from(User)
            .join(Settings)
            .outerjoin(MainScheduleInfo)
            .order_by(User.start_date)
        )
        async with session_factory() as session:
            rows = await session.execute(statement)
            return [UserStatistics(**row) for row in rows.mappings()]


database_statistics = DBStatistics()
