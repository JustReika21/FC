FROM python:3.14-slim AS runtime

WORKDIR /build/service
ENV UV_PROJECT_ENVIRONMENT=/app/.venv \
    PYTHONPATH=/app/src \
    PATH="/app/.venv/bin:$PATH"

RUN pip install --no-cache-dir uv
COPY --from=identity . /packages/platform_identity
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project --no-dev
WORKDIR /app
COPY alembic.ini ./
COPY alembic ./alembic
COPY src ./src

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn submission.main:app --host 0.0.0.0 --port 8000 --reload"]

FROM runtime AS test
RUN uv sync --locked --no-install-project --group dev --project /build/service

FROM runtime AS production
