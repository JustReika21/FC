FROM python:3.14-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock alembic.ini ./

RUN uv pip install . --system --group dev

COPY src/course .

CMD sh -c "alembic upgrade head && \
           uvicorn course.main:app --host 0.0.0.0 --port 8000 --reload"
