from typing import Any

from aiogram.types import TelegramObject, User
from aiogram.utils.i18n import I18nMiddleware

from tgbot.services.db_api import db_commands as database


class LanguageI18nMiddleware(I18nMiddleware):
    """Share the settings used for translation with the current update's handlers."""

    async def get_locale(self, event: TelegramObject, data: dict[str, Any]) -> str | None:
        tg_user: User | None = data.get("event_from_user")
        if tg_user is None:
            return None
        settings = await database.get_or_create_settings(tg_user)
        data["settings"] = settings
        return settings.language
