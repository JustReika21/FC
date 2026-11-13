from contextlib import asynccontextmanager

from fastapi import FastAPI

from python_runner.api.python_runner_router import python_runner_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(lifespan=lifespan)
app.include_router(python_runner_router, prefix='/api/v1/run/python', tags=['python'])
