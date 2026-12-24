FROM node:22.23.2-alpine AS styles-compiler

WORKDIR /app

COPY ./data/styles/ data/styles/
RUN npx sass --no-source-map data/styles/index.scss styles/index.css \
    && cp -R data/styles/fonts styles/


FROM python:3.12.13-bookworm AS dependencies

WORKDIR /app

RUN pip install poetry && python -m venv /venv
COPY poetry.lock pyproject.toml ./
RUN VIRTUAL_ENV=/venv POETRY_REQUESTS_MAX_RETRIES=3 poetry install --no-interaction --no-root --only main


FROM python:3.12.13-slim-bookworm

WORKDIR /app
ENV PATH="/venv/bin:$PATH"

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=dependencies /venv /venv
COPY --from=styles-compiler /app/styles data/compiled_html_pages/styles/
COPY data/html_templates/ data/html_templates/
COPY data/images/ data/images/
COPY tgbot/ tgbot/
RUN pybabel compile -d tgbot/locales -D messages
COPY alembic_migrations/ alembic_migrations/
COPY alembic.ini bot.py ./

ENTRYPOINT [ "/bin/sh", "-c" ]
