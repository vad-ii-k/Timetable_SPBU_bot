"""Schedule image regression tests using the compiled schedule styles."""

import asyncio
from datetime import date, timedelta
from io import BytesIO

import pytest
from PIL import Image

from tgbot.services.image_converter import get_rendered_image
from tgbot.services.schedule.class_schedule import EducatorSchedule, GroupSchedule

MONDAY = date(2026, 12, 21)


def _schedule(offsets, hours, groups):
    days = []
    for offset in offsets:
        day = MONDAY + timedelta(days=offset)
        events = [
            {
                "Start": f"{day}T{hour:02}:00",
                "End": f"{day}T{hour + 1:02}:30",
                "Subject": f"Подгруппа {group}, семинар",
                "LocationsDisplayText": "Корпус 1, 101",
                "EducatorsDisplayText": "Преподаватель А. В.",
                "IsCancelled": False,
            }
            for hour in hours
            for group in range(groups)
        ]
        days.append({"Day": f"{day}T00:00", "DayStudyEvents": events})

    return GroupSchedule(
        tt_url="https://example.org",
        from_date=MONDAY,
        to_date=MONDAY + timedelta(days=6),
        StudentGroupId=1,
        StudentGroupDisplayName="Группа 1",
        Days=days,
    )


@pytest.mark.asyncio
async def test_week_and_single_days():
    """A sole Monday lesson must not appear on an empty Tuesday."""
    schedule = _schedule(offsets=[0], hours=[9], groups=1)
    week, busy, empty = await asyncio.gather(
        get_rendered_image(schedule),
        get_rendered_image(schedule, MONDAY),
        get_rendered_image(schedule, MONDAY + timedelta(days=1)),
    )
    for photo, width in [(week, 2048), (busy, 1408), (empty, 1408)]:
        assert photo.filename == "21.12-27.12.png"
        with Image.open(BytesIO(photo.data)) as image:
            assert image.format == "PNG" and image.mode == "P"
            assert image.width == width
            image.verify()

    with Image.open(BytesIO(empty.data)) as free, Image.open(BytesIO(busy.data)) as occupied:
        assert free.height == 684 < occupied.height
    assert len(schedule.events_days) == 1


@pytest.mark.asyncio
async def test_empty_educator_day():
    """The API may return a day with no lessons instead of omitting it."""
    schedule = EducatorSchedule(
        tt_url="https://example.org",
        from_date=MONDAY,
        to_date=MONDAY + timedelta(days=6),
        EducatorMasterId=1,
        EducatorLongDisplayText="Преподаватель А. В.",
        EducatorEventsDays=[{"Day": f"{MONDAY}T00:00", "DayStudyEvents": []}],
    )
    assert schedule.events_days == []
    photo = await get_rendered_image(schedule, MONDAY)
    with Image.open(BytesIO(photo.data)) as image:
        assert image.size == (1408, 684)


@pytest.mark.asyncio
async def test_week_with_parallel_classes():
    """Weekly documents may exceed the photo aspect ratio but must fit in memory."""
    schedule = _schedule(offsets=[0, 2, 4], hours=range(8, 20, 2), groups=12)
    photo = await get_rendered_image(schedule)
    with Image.open(BytesIO(photo.data)) as image:
        assert image.height > 20 * image.width
        assert image.width * image.height <= 10_000_000 + image.height
        assert image.convert("RGB").getpixel((0, image.height - 4))[0] < 50


@pytest.mark.asyncio
async def test_day_with_parallel_classes():
    """Daily notifications must fit into one Telegram photo, including the footer."""
    schedule = _schedule(offsets=[0], hours=range(8, 20, 2), groups=8)
    photo = await get_rendered_image(schedule, MONDAY)
    with Image.open(BytesIO(photo.data)) as image:
        assert image.width < 1408
        assert image.width + image.height <= 10000
        assert image.height <= 20 * image.width
        assert image.convert("RGB").getpixel((0, image.height - 4))[0] < 50
