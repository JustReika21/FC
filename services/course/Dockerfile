# syntax=docker/dockerfile:1
FROM python:3.14.10-slim AS dependencies
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/app/.venv \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never
WORKDIR /build/service
COPY --from=identity /pyproject.toml /packages/platform_identity/pyproject.toml
COPY --from=identity /src /packages/platform_identity/src
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project --no-dev --no-editable

FROM python:3.14.10-slim AS runtime
LABEL org.opencontainers.image.source="https://github.com/JustReika21/FC"
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app/src \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY --from=dependencies /app/.venv /app/.venv
COPY --chmod=0644 alembic.ini ./
COPY --chmod=u=rwX,go=rX alembic ./alembic
COPY --chmod=u=rwX,go=rX src ./src
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn course.main:app --host 0.0.0.0 --port 8000 --workers 1"]

FROM runtime AS development
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn course.main:app --host 0.0.0.0 --port 8000 --reload"]

FROM dependencies AS test-dependencies
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project --group dev --no-editable

FROM runtime AS test
COPY --from=test-dependencies /app/.venv /app/.venv
COPY --chmod=u=rwX,go=rX tests ./tests

FROM runtime AS production
RUN groupadd --system --gid 10001 app \
    && useradd --no-log-init --no-create-home --uid 10001 --gid 10001 app \
    && install -d -o 10001 -g 10001 /app/covers
USER 10001:10001
