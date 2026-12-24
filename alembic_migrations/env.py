"""Run Alembic with the same asyncpg driver as the bot."""

import asyncio
from logging.config import fileConfig

from alembic import context

from tgbot.services.db_api.db_models import Base, engine

if context.config.config_file_name:
    fileConfig(context.config.config_file_name)


def run_migrations(connection=None):
    if connection is None:
        context.configure(url=engine.url, target_metadata=Base.metadata, literal_binds=True)
    else:
        context.configure(connection=connection, target_metadata=Base.metadata)

    with context.begin_transaction():
        context.run_migrations()


async def run_online():
    try:
        async with engine.connect() as connection:
            await connection.run_sync(run_migrations)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    run_migrations()
else:
    asyncio.run(run_online())
