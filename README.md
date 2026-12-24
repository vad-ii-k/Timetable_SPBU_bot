<p align="center">
    <a href="https://t.me/timetable_SPBU_bot?start" target="_blank">
        <img alt="Telegram badge" src="https://img.shields.io/badge/Telegram-%40Timetable__SPBU__bot-2FA8DF?logo=Telegram">
    </a>
    <img alt="GitHub last commit"  src="https://img.shields.io/github/last-commit/vad-ii-k/Timetable_SPBU_bot/master?logo=github">
    <a href="https://codeclimate.com/github/vad-ii-k/Timetable_SPBU_bot/maintainability">
        <img src="https://api.codeclimate.com/v1/badges/022748d512cfa936f3b5/maintainability" />
    </a>
    <a href="https://github.com/vad-ii-k/Timetable_SPBU_bot/actions/workflows/pylint.yml" target="_blank">
        <img alt="Pylint" src="https://github.com/vad-ii-k/Timetable_SPBU_bot/actions/workflows/pylint.yml/badge.svg?branch=master">
    </a>
    <a href="https://app.codacy.com/gh/vad-ii-k/Timetable_SPBU_bot/dashboard?utm_source=gh&utm_medium=referral&utm_content=&utm_campaign=Badge_grade" target="_blank">
        <img alt="Codacy Badge" src="https://app.codacy.com/project/badge/Grade/3a264756dd7a4342a72bcea0272c3dc7">
    </a>
</p>
<img alt="Bot logo" align="right" width="230" src=".github/images/bot_pic.png"/>

# Telegram bot for SPBU timetable

> Educational practice of the 4-5th semesters of St. Petersburg State University

# [Bot](https://t.me/timetable_SPBU_bot?start)

<div>
    <a href="https://t.me/timetable_SPBU_bot?start" target="_blank">
        <img alt="Telegram logo" align="left" src=".github/images/telegram_logo.png" width="85">
    </a>
    <hr>
    <p align="center">🤖 This is a bot for quick access to the schedule of classes for students and teachers of SPBU</p>
    <hr>
</div>

## Demonstration

<p align="center">
    <img alt="Bot demo" src=".github/images/demo.gif">
</p>

## Features

```diff
+ Getting a group schedule by group name
+ Getting a group schedule using program navigation
+ Getting a teacher's schedule by last name
+ Subscribe to the group/teacher schedule
+ Getting a schedule with an image
+ English language support
```

## Schedule images

Docker compiles the SCSS and copies the fonts. For local rendering and tests, install
[WeasyPrint’s system dependencies](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html)
and run these commands from the repository root.

```sh
npx sass data/styles/index.scss data/compiled_html_pages/styles/index.css
cp -R data/styles/fonts data/compiled_html_pages/styles/
poetry run python -m pytest
```

## Author

* **Sazanov Vadim** — [@vad_ii_k](https://t.me/vad_ii_k)

## License

This project is licensed under the MIT License - see
the [LICENSE](https://github.com/vad-ii-k/Timetable_SPBU_bot/blob/master/LICENSE) file for details

## Used technologies

<div>
    <a href="https://github.com/python/cpython" target="_blank">
        <img alt="Python logo" align="left" src="https://www.python.org/static/img/python-logo.png" height="35px">
    </a>
    <a href="https://github.com/python-poetry/poetry" target="_blank">
        <img alt="Poetry logo" align="left" src="https://python-poetry.org/images/logo-origami.svg" height="35px">
    </a>
    <a href="https://github.com/aiogram/aiogram" target="_blank">
        <img alt="Aiogram logo" align="left" src="https://avatars.githubusercontent.com/u/33784865?s=200&v=4" height="35px">
    </a>
    <a href="https://github.com/pydantic/pydantic" target="_blank">
        <img alt="Pydantic logo" align="left" src="https://docs.pydantic.dev/latest/logo-white.svg" height="35px">
    </a>
    <a href="https://github.com/sqlalchemy" target="_blank">
        <img alt="SQLAlchemy logo" align="left" src="https://www.sqlalchemy.org/img/sqla_logo.png" height="35px">
    </a>
    <a href="https://github.com/psycopg/psycopg2" target="_blank">
        <img alt="Psycopg2 logo" align="left" src="https://avatars.githubusercontent.com/u/2947270?s=200&v=4" height="35px">
    </a>
    <a href="https://github.com/python-babel/babel" target="_blank">
        <img alt="Babel logo" align="left" src="https://avatars.githubusercontent.com/u/14215782?s=200&v=4" height="35px">
    </a>
    <a href="https://github.com/aio-libs/aiohttp" target="_blank">
        <img alt="Aiohttp logo" align="left" src="https://docs.aiohttp.org/en/stable/_static/aiohttp-plain.svg" height="35px">
    </a>
    <a href="https://github.com/redis/redis-py" target="_blank">
        <img alt="Redis logo" align="left" src="https://avatars.githubusercontent.com/u/1529926?s=200&v=4" height="35px">
    </a>
    <a href="https://github.com/Krukov/cashews" target="_blank">
        <img alt="Cashews logo" align="left" src="https://github.githubassets.com/images/icons/emoji/unicode/1f954.png" height="35px">
    </a>
    <a href="https://github.com/pallets/jinja" target="_blank">
        <img alt="Jinja logo" align="left" src="https://jinja.palletsprojects.com/en/3.1.x/_images/jinja-logo.png" height="35px">
    </a>
    <a href="https://weasyprint.org/">WeasyPrint</a>
    <a href="https://github.com/pdoc3/pdoc" target="_blank">
        <img alt="Pdoc logo" align="left" src="https://avatars.githubusercontent.com/u/46306955?s=200&v=4" height="35px">
    </a>
    <a href="https://github.com/PyCQA/pylint" target="_blank">
        <img alt="Pylint logo" align="left" src="https://avatars.githubusercontent.com/u/8749848?s=200&v=4" height="35px">
    </a>
    <a href="https://github.com/docker" target="_blank">
        <img alt="Docker logo" src="https://github.com/microsoft/docker/blob/master/docs/static_files/docker-logo-compressed.png?raw=true" height="35px">
    </a>
    <a href="https://github.com/actions" target="_blank">
        <img alt="Github actions logo" align="left" src="https://avatars.githubusercontent.com/u/44036562?s=200&v=4" height="35px">
    </a>
</div>
