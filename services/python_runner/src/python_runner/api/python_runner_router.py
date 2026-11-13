from fastapi import APIRouter, Depends, status

from python_runner.dependencies import get_python_runner_service
from python_runner.services.python_runner_service import PythonRunnerService

python_runner_router = APIRouter()


@python_runner_router.post(
    '/',
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
async def run_python_code(
    service: PythonRunnerService = Depends(get_python_runner_service),
) -> dict[str, str]:
    return {'hello': 'python_runner'}
