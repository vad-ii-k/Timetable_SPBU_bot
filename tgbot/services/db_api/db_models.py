"""PostgreSQL models shared by the bot and Alembic."""

from datetime import date, time

from sqlalchemy import BigInteger, ForeignKey, Index, Sequence, String, false, func
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from tgbot.config import app_config

engine = create_async_engine(app_config.database.connection_url, pool_pre_ping=True)
session_factory = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Database schema managed by Alembic."""


class User(Base):
    """Telegram user."""

    __tablename__ = "user"

    user_id: Mapped[int] = mapped_column(Sequence("user_id_seq"), primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger)
    full_name: Mapped[str] = mapped_column(String(100))
    username: Mapped[str | None] = mapped_column(String(50))
    start_date: Mapped[date] = mapped_column(default=func.current_date(), server_default=func.current_date())
    is_bot_blocked: Mapped[bool] = mapped_column(server_default=false())


class Settings(Base):
    """User settings."""

    __tablename__ = "settings"

    settings_id: Mapped[int] = mapped_column(Sequence("settings_id_seq"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.user_id"))
    daily_summary: Mapped[time | None]
    notification_of_lesson: Mapped[time | None]
    schedule_view_is_picture: Mapped[bool] = mapped_column(default=False, server_default=false())
    language: Mapped[str] = mapped_column(String(2))


class Group(Base):
    """Student group in the timetable directory."""

    __tablename__ = "group"
    __table_args__ = (Index("group_idx_name", "name"),)

    group_id: Mapped[int] = mapped_column(Sequence("group_id_seq"), primary_key=True)
    tt_id: Mapped[int]
    name: Mapped[str] = mapped_column(String(150))


class MainScheduleInfo(Base):
    """The user's main schedule."""

    __tablename__ = "main_schedule_info"
    __table_args__ = (Index("main_schedule_info_idx_user_id", "user_id", unique=True),)

    user_id: Mapped[int] = mapped_column(ForeignKey("user.user_id"))
    timetable_id: Mapped[int]
    user_type_is_student: Mapped[bool]
    name: Mapped[str] = mapped_column(String(150))

    # The existing table identifies rows by a unique index, without a primary key.
    __mapper_args__ = {"primary_key": [user_id]}
