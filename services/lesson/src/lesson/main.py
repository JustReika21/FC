from contextlib import asynccontextmanager

from fastapi import FastAPI

from lesson.api.router import lesson_router
from lesson.exc.exception_handlers import register_lesson_exception_handlers

from httpx import AsyncClient


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http_client = AsyncClient(timeout=10)

    yield

    await app.state.http_client.aclose()


app = FastAPI(lifespan=lifespan)

app.include_router(lesson_router, prefix='/api/v1/lessons')

register_lesson_exception_handlers(app)
