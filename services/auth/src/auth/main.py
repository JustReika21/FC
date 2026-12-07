from contextlib import asynccontextmanager

from fastapi import FastAPI

from auth.api.router import auth_router
from auth.exc.exception_handlers import register_auth_exception_handlers
from auth.rabbitmq.rabbitmq_connect import RabbitMQ
from auth.settings import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    rabbit = RabbitMQ()
    app.state.rabbit = rabbit
    await rabbit.connect()

    try:
        yield
    finally:
        await rabbit.close()


app = FastAPI(lifespan=lifespan)
app.include_router(auth_router, prefix='/api/v1/auth')

register_auth_exception_handlers(app)
