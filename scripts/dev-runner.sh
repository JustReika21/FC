#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
compose=(docker compose -p "${COMPOSE_PROJECT_NAME:-dev}" --env-file .env.dev
    -f compose.yaml -f compose.dev.yaml)

if [[ "$(uname -s)" == Linux && ( ! -r /dev/kvm || ! -w /dev/kvm ) ]]; then
    echo 'Microsandbox on Linux requires read/write access to /dev/kvm.' >&2
    exit 1
fi

cd "$root/services/python_runner"
uv sync --locked

export MSB_HOME="${MSB_HOME:-${XDG_STATE_HOME:-$HOME/.local/state}/fc-python-runner}"
export PYTHON_RUNNER_STARTUP_TIMEOUT_SECONDS="${PYTHON_RUNNER_STARTUP_TIMEOUT_SECONDS:-120}"

# Validate the native hypervisor before stopping the Compose worker.
uv run --locked --no-sync python -c '
import asyncio
from python_runner.execution.code_runner import PythonCodeRunner

asyncio.run(PythonCodeRunner().check_runtime())
'

cd "$root"
"${compose[@]}" up -d --wait --scale python-runner=0

cd "$root/services/python_runner"
exec uv run --locked --no-sync --env-file "$root/.env.dev" python -c '
import os
import sys

from yarl import URL

broker = URL(os.environ["RABBITMQ_URL"])
if broker.host == "rabbitmq":
    broker = broker.with_host("127.0.0.1")
os.environ["RABBITMQ_URL"] = str(broker)
os.environ["LESSON_SERVICE_ORIGIN"] = "http://127.0.0.1:8002"
os.environ["PYTHON_RUNNER_EXECUTION_ENABLED"] = "true"
os.execv(sys.executable, [
    sys.executable, "-m", "uvicorn", "python_runner.main:app",
    "--host", "127.0.0.1", "--port", "8010", "--reload",
])
'
