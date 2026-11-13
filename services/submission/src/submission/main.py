from contextlib import asynccontextmanager

from fastapi import FastAPI
from httpx import AsyncClient

from submission.api.submission_router import submission_router
from submission.exc.exception_handlers import register_submission_exception_handlers


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http_client = AsyncClient(timeout=10)

    yield

    await app.state.http_client.aclose()


app = FastAPI(lifespan=lifespan)
app.include_router(submission_router, prefix='/api/v1/submissions', tags=['submissions'])
register_submission_exception_handlers(app)
