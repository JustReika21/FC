import aio_pika
from aio_pika.abc import AbstractChannel, AbstractExchange, ExchangeType, \
    AbstractQueue, AbstractRobustConnection

from lesson.settings import settings


class RabbitMQ:
    def __init__(self):
        self.connection: AbstractRobustConnection | None = None
        self.channel: AbstractChannel | None = None

        self.lesson_exchange: AbstractExchange | None = None
        self.course_exchange: AbstractExchange | None = None

        self.lesson_queue: AbstractQueue | None = None
        self.course_queue: AbstractQueue | None = None

    async def connect(self) -> None:
        self.connection = await aio_pika.connect_robust(
            settings.RABBITMQ_URL
        )

        self.channel = await self.connection.channel()

        await self._declare_exchanges()
        await self._declare_queues()
        await self._bind_queues()

    async def close(self) -> None:
        await self.connection.close()

    async def _declare_exchanges(self) -> None:
        self.lesson_exchange = await self.channel.declare_exchange(
            name='lesson.events',
            type=ExchangeType.TOPIC,
            durable=True,
        )

        self.course_exchange = await self.channel.declare_exchange(
            name='course.events',
            type=ExchangeType.TOPIC,
            durable=True,
        )

    async def _declare_queues(self) -> None:
        self.lesson_queue = await self.channel.declare_queue(
            name='lesson.queue',
            durable=True,
        )

        self.course_queue = await self.channel.declare_queue(
            name='course.queue',
            durable=True,
        )

    async def _bind_queues(self) -> None:
        await self.lesson_queue.bind(
            self.lesson_exchange,
            routing_key='lesson.#',
        )

        await self.course_queue.bind(
            self.course_exchange,
            routing_key='course.#',
        )
