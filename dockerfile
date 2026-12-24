FROM node:26.15.1-alpine3.25 AS styles
WORKDIR /styles

COPY data/styles/ .
RUN npx sass --no-source-map index.scss /dist/index.css && cp -R fonts /dist/


FROM python:3.14.11-slim-trixie AS base
WORKDIR /app


FROM base AS dependencies
RUN pip install poetry && python -m venv /venv
COPY poetry.lock pyproject.toml ./
RUN VIRTUAL_ENV=/venv POETRY_REQUESTS_MAX_RETRIES=3 \
    poetry install --only main --no-root --no-interaction


FROM base
ENV PATH="/venv/bin:$PATH"

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=dependencies /venv /venv
COPY --from=styles /dist/ data/compiled_html_pages/styles/
COPY --exclude=data/styles --exclude=poetry.lock --exclude=pyproject.toml . .
RUN pybabel compile -d tgbot/locales -D messages

ENTRYPOINT [ "/bin/sh", "-c" ]
