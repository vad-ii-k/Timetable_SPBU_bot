"""Handling related to settings"""

import datetime

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery
from aiogram.utils.i18n import gettext as _

from tgbot.handlers.commands import settings_command
from tgbot.handlers.helpers import delete_message
from tgbot.keyboards.inline import create_settings_daily_summary_keyboard, create_settings_keyboard
from tgbot.misc.cb_data import (
    ScheduleSubscriptionCallbackFactory,
    SettingsCallbackFactory,
    SettingsDailySummaryCallbackFactory,
)
from tgbot.services.db_api import db_commands as database
from tgbot.services.db_api.db_models import Settings

router = Router()


@router.callback_query(SettingsCallbackFactory.filter(F.type == "daily_summary"))
async def daily_summary_callback(callback: CallbackQuery, settings: Settings):
    """Show available summary times if a main schedule is set."""
    if await database.get_main_schedule(settings.user_id):
        await callback.message.edit_text(
            text=_(
                "⚙️<b> Выберите время для получения\n"
                "ㅤㅤ сводки расписания на день</b>\n"
                "Заранее вечером в ┃ В день занятий в"
            ),
            reply_markup=await create_settings_daily_summary_keyboard(settings.daily_summary),
        )
        await callback.answer(cache_time=1)
    else:
        await callback.answer(
            text=_("⚠️ Для настройки уведомлений необходимо наличие основного расписания"),
            show_alert=True,
            cache_time=1,
        )


@router.callback_query(SettingsDailySummaryCallbackFactory.filter())
async def settings_daily_summary_callback(
    callback: CallbackQuery, callback_data: SettingsDailySummaryCallbackFactory, settings: Settings
):
    """Save the summary time and show the current settings."""
    if callback_data.choice != "back":
        value = datetime.time(int(callback_data.choice)) if callback_data.choice != "disabling" else None
        settings = await database.update_settings(settings.settings_id, daily_summary=value)
        await callback.answer(text=_("Настройки обновлены ✅"), show_alert=False)
    await callback.message.delete()
    await settings_command(callback.message, settings)


@router.callback_query(SettingsCallbackFactory.filter(F.type == "schedule_view"))
async def settings_view_callback(callback: CallbackQuery, settings: Settings):
    """Toggle the default schedule format."""
    settings = await database.update_settings(
        settings.settings_id, schedule_view_is_picture=not settings.schedule_view_is_picture
    )
    await callback.message.edit_reply_markup(reply_markup=await create_settings_keyboard(settings))
    await callback.answer(text=_("Настройки обновлены ✅"), show_alert=False)


@router.callback_query(SettingsCallbackFactory.filter(F.type == "language"))
async def settings_language_callback(callback: CallbackQuery, settings: Settings):
    """Switch between Russian and English."""
    await database.update_settings(settings.settings_id, language="en" if settings.language == "ru" else "ru")
    await callback.answer(
        text=_("The language has been successfully changed to 🇬🇧\n" "Messages will now be sent in English"),
        show_alert=True,
    )
    await callback.message.delete()


@router.callback_query(ScheduleSubscriptionCallbackFactory.filter())
async def schedule_subscription_callback(
    callback: CallbackQuery, callback_data: ScheduleSubscriptionCallbackFactory, state: FSMContext, settings: Settings
):
    """Save the selected schedule if the user confirms."""
    if callback_data.answer:
        data = await state.get_data()
        tt_id = data.get("tt_id")
        if tt_id is None:
            await callback.answer(_("⚠️ Сначала выберите расписание"), show_alert=True)
            await delete_message(callback.message)
            return
        await database.set_main_schedule(
            user_id=settings.user_id,
            tt_id=int(tt_id),
            user_type=data.get("user_type"),
            schedule_name=data.get("schedule_name"),
        )
        instruction = await callback.message.answer(
            _(
                "Вы подписались на расписание! ✅\n"
                "Воспользуйтесь командой:\n"
                "— /my_schedule для просмотра своего основного расписания\n"
                "— /settings для настройки уведомлений"
            )
        )
        await callback.message.delete()
        await delete_message(instruction, 60)
        await state.set_data({})
    else:
        await callback.answer(text=_("Вы отказались от подписки! ❌"), show_alert=False)
        await callback.message.delete()
