"""Render schedule HTML to a Telegram PNG without starting a browser."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from io import BytesIO
from itertools import groupby
from math import sqrt
from operator import attrgetter
from pathlib import Path

import pypdfium2 as pdfium
from aiogram.types import BufferedInputFile
from babel.dates import format_date
from jinja2 import Environment, FileSystemLoader
from weasyprint import CSS, HTML

from tgbot.services.schedule.class_schedule import EducatorSchedule, GroupSchedule

DATA = Path(__file__).resolve().parents[2] / "data"
# PDFium is not thread-safe. Serialize rendering without blocking Telegram updates.
RENDERER = ThreadPoolExecutor(max_workers=1, thread_name_prefix="schedule")

templates = Environment(loader=FileSystemLoader(DATA / "html_templates"), autoescape=True)
templates.filters["date_format_ru"] = lambda value: format_date(value, "EEEE, d MMM", locale="ru")
templates.filters["events_group_by"] = lambda events, *fields: groupby(events, attrgetter(*fields))


def _render(schedule, day):
    dates = [day] if day else [schedule.from_date + timedelta(days=i) for i in range(6)]
    html = templates.get_template("schedule.html").render(
        schedule=schedule, day=day, dates=dates, events={item.day: item for item in schedule.events_days}
    )

    # Only daily photos have Telegram's 20:1 limit. Weeks are sent as documents.
    width = 1408 if day else 2048
    page_height = width * 20 if day else 100_000
    source = HTML(string=html, base_url=DATA / "compiled_html_pages")
    css = CSS(string=f"@page {{ size: {width}px {page_height}px; margin: 0 }}")
    document = source.render(stylesheets=[css])
    if len(document.pages) != 1:
        raise ValueError(f"Schedule exceeds {page_height}px in height")
    return _to_png(document, day)


def _to_png(document, day):
    page = document.pages[0]
    height = page.anchors["end"][1]

    # Leave room for pixel rounding on photos. Limit weekly bitmap memory by area.
    if day:
        scale = min(1, 9998 / (page.width + height))
    else:
        scale = min(1, sqrt(10_000_000 / (page.width * height)))

    # PDF points are 1/72 inch, CSS pixels 1/96.
    crop = (0, (page.height - height) * 72 / 96, 0, 0)
    with pdfium.PdfDocument(document.write_pdf(full_fonts=True)) as pdf:
        bitmap = pdf[0].render(scale=scale * 96 / 72, crop=crop)
        image = bitmap.to_pil().quantize(colors=192)
    output = BytesIO()
    image.save(output, "PNG", optimize=True)
    return output.getvalue()


async def get_rendered_image(schedule: GroupSchedule | EducatorSchedule, day: date | None = None) -> BufferedInputFile:
    """Render a selected day or the full Monday–Saturday grid."""
    data = await asyncio.get_running_loop().run_in_executor(RENDERER, _render, schedule, day)
    return BufferedInputFile(data, filename=f"{schedule.from_date:%d.%m}-{schedule.to_date:%d.%m}.png")
