FROM python:3.14-slim AS base

ENV PYTHONPATH=/app/src
#    PYTHONDONTWRITEBYTECODE=1 \
#    PYTHONUNBUFFERED=1 \


WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock alembic.ini ./

RUN uv pip install . --system --group dev

COPY src/submission .

CMD sh -c "alembic upgrade head && \
           uvicorn submission.main:app --host 0.0.0.0 --port 8000 --reload"
