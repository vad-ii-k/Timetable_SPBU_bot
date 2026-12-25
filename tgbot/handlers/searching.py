"""Handling the selection of a group or teacher from the suggested list"""

import asyncio
import json

from aiogram import F, Router, flags, html
from aiogram.enums import ChatAction, ChatType
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.i18n import gettext as _
from redis.asyncio import Redis

from tgbot.config import bot
from tgbot.handlers.helpers import answer_callback_quietly, delete_message, send_schedule
from tgbot.keyboards.inline import (
    create_educators_keyboard,
    create_groups_keyboard,
    create_schedule_subscription_keyboard,
)
from tgbot.misc.cb_data import ScheduleSubscriptionCallbackFactory, TTObjectChoiceCallbackFactory
from tgbot.misc.states import Searching
from tgbot.services.db_api import db_commands as database
from tgbot.services.db_api.db_models import Settings
from tgbot.services.schedule.data_classes import UserType
from tgbot.services.timetable_api.timetable_api import educator_search

router = Router()
SUBSCRIPTION_TTL = 60


@router.message(Searching.getting_educator_choice)
@flags.chat_action(ChatAction.TYPING)
async def getting_choice_for_educator(message: Message, state: FSMContext):
    """
    Handling the selection of a teacher from the suggested list
    :param message:
    :param state:
    """
    if not message.text:
        await message.answer(_("Пожалуйста, отправьте фамилию текстом."))
        return
    teachers_list = await educator_search(message.text)
    if len(teachers_list) == 0:
        await message.answer(
            _(
                '❌ Преподаватель "<i>{last_name}</i>" не найден!\n'
                "Пожалуйста, введите другую фамилию:".format(last_name=html.quote(message.text))
            )
        )
    elif len(teachers_list) > 50:
        await message.answer(
            _(
                '❌ Фамилия "<i>{last_name}</i>" очень распространена\n'
                "Попробуйте ввести фамилию и первую букву имени:".format(last_name=message.text)
            )
        )
    else:
        await message.answer(
            text=_("⬇️ Выберите преподавателя из списка:"),
            reply_markup=await create_educators_keyboard(teachers_list),
        )
        await state.set_state(Searching.choosing)


@router.message(Searching.getting_group_choice)
async def getting_choice_for_student(message: Message, state: FSMContext):
    """
    Handling the selection of a group from the suggested list
    :param message:
    :param state:
    """
    if not message.text:
        await message.answer(_("Пожалуйста, отправьте название группы текстом."))
        return
    groups_list = await database.get_groups_by_name(message.text)
    if len(groups_list) == 0:
        await message.answer(
            _(
                'Группа "<i>{group_name}</i>" не найдена!\n'
                "Попробуйте ещё раз или воспользуйтесь навигацией с помощью команды /start:".format(
                    group_name=html.quote(message.text)
                )
            )
        )
    elif len(groups_list) > 50:
        await message.answer(
            _(
                'Групп, содержащих в названии "<i>{group_name}</i>" слишком много!\n'
                "Попробуйте ввести подробнее:".format(group_name=message.text)
            )
        )
    else:
        await message.answer(
            text=_("⬇️ Выберите группу из списка:"),
            reply_markup=await create_groups_keyboard(groups_list),
        )
        await state.set_state(Searching.choosing)


@router.callback_query(TTObjectChoiceCallbackFactory.filter(), Searching.choosing)
@flags.chat_action(ChatAction.TYPING)
async def sending_schedule_after_search(
    callback: CallbackQuery,
    callback_data: TTObjectChoiceCallbackFactory,
    state: FSMContext,
    settings: Settings,
    redis: Redis,
):
    """Send the selected group or educator schedule."""
    await callback.message.delete()
    await state.set_state(state=None)
    tg_user_id = callback.from_user.id
    tt_id, user_type = callback_data.tt_id, callback_data.user_type
    name = await send_schedule(tg_user_id, settings, tt_id, user_type)
    current = await database.get_main_schedule(settings.user_id)
    is_student = user_type == UserType.STUDENT
    if current is None or current.timetable_id != tt_id or current.user_type_is_student != is_student:
        await send_subscription_question(redis, tg_user_id, tt_id, user_type, name)


def _subscription_key(user_id: int, message_id: int) -> str:
    return f"subscription:{user_id}:{message_id}"


async def send_subscription_question(
    redis: Redis, tg_user_id: int, tt_id: int, user_type: UserType, schedule_name: str
) -> None:
    """Bind the offer to its private message, independently of the current search."""
    question = await bot.send_message(
        chat_id=tg_user_id,
        text=_(
            "ℹ️ Для быстрого доступа 💨 к расписанию командой /my_schedule "
            "и возможности настроить уведомления 🔔 о предстоящих занятиях необходимо подписаться на расписание\n"
            "⚙️ Хотите сделать это расписание своим основным?"
        ),
        reply_markup=await create_schedule_subscription_keyboard(),
    )
    offer = {"tt_id": tt_id, "user_type": user_type, "schedule_name": schedule_name}
    await redis.set(_subscription_key(tg_user_id, question.message_id), json.dumps(offer), ex=SUBSCRIPTION_TTL)
    asyncio.create_task(delete_message(question, SUBSCRIPTION_TTL))


@router.callback_query(F.message.chat.type == ChatType.PRIVATE, ScheduleSubscriptionCallbackFactory.filter())
async def schedule_subscription_callback(
    callback: CallbackQuery, callback_data: ScheduleSubscriptionCallbackFactory, redis: Redis, settings: Settings
):
    """Save the selected schedule if the user confirms."""
    offer = await redis.getdel(_subscription_key(callback.from_user.id, callback.message.message_id))
    if not callback_data.answer:
        await callback.answer(text=_("Вы отказались от подписки! ❌"), show_alert=False)
    elif offer is None:
        await callback.answer(_("⚠️ Сначала выберите расписание"), show_alert=True)
    else:
        await database.set_main_schedule(user_id=settings.user_id, **json.loads(offer))
        await answer_callback_quietly(callback, cache_time=0)
        instruction = await callback.message.answer(
            _(
                "Вы подписались на расписание! ✅\n"
                "Воспользуйтесь командой:\n"
                "— /my_schedule для просмотра своего основного расписания\n"
                "— /settings для настройки уведомлений"
            )
        )
        asyncio.create_task(delete_message(instruction, 60))
    await delete_message(callback.message)
