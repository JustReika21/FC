FROM python:3.14-slim

ENV PYTHONPATH=/app/src \
    HOME=/var/lib/microsandbox \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN mkdir -p /var/lib/microsandbox

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl libkrb5-3 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir uv

COPY pyproject.toml uv.lock ./
RUN uv pip install --system .

COPY src/python_runner ./src/python_runner

CMD ["uvicorn", "python_runner.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
