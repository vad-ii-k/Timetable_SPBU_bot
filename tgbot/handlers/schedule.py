"""Navigation between days, weeks and schedule formats."""

from aiogram import F, Router, flags
from aiogram.enums import ChatAction, ContentType
from aiogram.types import CallbackQuery

from tgbot.handlers.helpers import answer_callback_quietly, change_message_to_loading, delete_message
from tgbot.keyboards.inline import create_schedule_keyboard
from tgbot.misc.cb_data import ScheduleCallbackFactory
from tgbot.services.schedule.getting_shedule import get_image_day_schedule, get_text_day_schedule, get_week_schedule

router = Router()


async def _replace_schedule(callback: CallbackQuery, data: ScheduleCallbackFactory, *, is_picture: bool) -> None:
    """Replace the current schedule and keep the keyboard in sync with its content."""
    message = callback.message
    await answer_callback_quietly(callback)
    await change_message_to_loading(message)
    if data.week_counter is not None:
        text, photo, _ = await get_week_schedule(data.tt_id, data.user_type, data.week_counter, is_picture=is_picture)
    elif is_picture:
        text, photo = await get_image_day_schedule(data.tt_id, data.user_type, data.day_counter)
    else:
        text = await get_text_day_schedule(data.tt_id, data.user_type, data.day_counter)
        photo = None

    keyboard = await create_schedule_keyboard(is_photo=is_picture, callback_data=data)
    if photo is not None:
        await message.answer_document(document=photo, caption=text, reply_markup=keyboard)
    else:
        await message.answer(text=text, reply_markup=keyboard)
    await delete_message(message)


@router.callback_query(ScheduleCallbackFactory.filter(F.button.in_({"1-1", "1-2", "1-3"})))
@flags.chat_action(ChatAction.TYPING)
async def schedule_days_callback(callback: CallbackQuery, callback_data: ScheduleCallbackFactory):
    """Show the previous day, today or the next day."""
    callback_data.week_counter = None
    day = callback_data.day_counter or 0
    match callback_data.button:
        case "1-1":
            callback_data.day_counter = day - 1
        case "1-2":
            callback_data.day_counter = 0
        case "1-3":
            callback_data.day_counter = day + 1
    await _replace_schedule(callback, callback_data, is_picture=callback.message.content_type == ContentType.DOCUMENT)


@router.callback_query(ScheduleCallbackFactory.filter(F.button.in_({"2-1", "2-2"})))
@flags.chat_action(ChatAction.TYPING)
async def schedule_weeks_callback(callback: CallbackQuery, callback_data: ScheduleCallbackFactory):
    """Show this week or the next one."""
    callback_data.day_counter = None
    week = callback_data.week_counter or 0
    callback_data.week_counter = 0 if callback_data.button == "2-1" else week + 1
    await _replace_schedule(callback, callback_data, is_picture=callback.message.content_type == ContentType.DOCUMENT)


@router.callback_query(
    ScheduleCallbackFactory.filter(F.button == "3-1"), F.message.document, flags={"chat_action": ChatAction.TYPING}
)
@router.callback_query(
    ScheduleCallbackFactory.filter(F.button == "3-1"),
    ~F.message.document,
    flags={"chat_action": ChatAction.UPLOAD_DOCUMENT},
)
async def toggle_schedule_view(callback: CallbackQuery, callback_data: ScheduleCallbackFactory):
    """Keep the selected day or week when switching format."""
    await _replace_schedule(callback, callback_data, is_picture=not callback.message.document)
