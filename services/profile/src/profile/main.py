from contextlib import asynccontextmanager

from fastapi import FastAPI

from profile.api.profile_router import profile_router
from profile.exc.exception_handlers import register_profile_exception_handlers
from profile.exc.exceptions import ProfileCreationError
from profile.rabbitmq.consumer import Consumer
from profile.rabbitmq.rabbitmq_connect import RabbitMQ


@asynccontextmanager
async def lifespan(app: FastAPI):
    rabbit = RabbitMQ()
    app.state.rabbit = rabbit
    await rabbit.connect()

    auth_consumer = Consumer(queue=rabbit.auth_queue)
    await auth_consumer.start()

    yield

    await auth_consumer.stop()
    await rabbit.close()


app = FastAPI(lifespan=lifespan)
app.include_router(profile_router, prefix='/api/v1/profiles', tags=['profiles'])

register_profile_exception_handlers(app)
