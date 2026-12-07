import aio_pika
from aio_pika.abc import (
    AbstractChannel,
    AbstractExchange,
    AbstractQueue,
    AbstractRobustConnection,
    ExchangeType,
)

from python_runner.settings import settings


class RabbitMQ:
    def __init__(self):
        self.connection: AbstractRobustConnection | None = None
        self.channel: AbstractChannel | None = None

        self.lesson_exchange: AbstractExchange | None = None
        self.submission_exchange: AbstractExchange | None = None
        self.runner_exchange: AbstractExchange | None = None

        self.lesson_queue: AbstractQueue | None = None
        self.submission_queue: AbstractQueue | None = None

    async def connect(self) -> None:
        self.connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        self.channel = await self.connection.channel()
        await self.channel.set_qos(prefetch_count=1)

        await self._declare_exchanges()
        await self._declare_queues()
        await self._bind_queues()

    @property
    def ready(self) -> bool:
        return (
            self.connection is not None
            and self.connection.connected.is_set()
            and self.channel is not None
            and not self.channel.is_closed
        )

    async def close(self) -> None:
        if self.connection is not None and not self.connection.is_closed:
            await self.connection.close()

    async def _declare_exchanges(self) -> None:
        self.lesson_exchange = await self.channel.declare_exchange(
            name='lesson.events',
            type=ExchangeType.TOPIC,
            durable=True,
        )
        self.submission_exchange = await self.channel.declare_exchange(
            name='submission.events',
            type=ExchangeType.TOPIC,
            durable=True,
        )
        self.runner_exchange = await self.channel.declare_exchange(
            name='runner.events',
            type=ExchangeType.TOPIC,
            durable=True,
        )

    async def _declare_queues(self) -> None:
        self.lesson_queue = await self.channel.declare_queue(
            name='lesson.queue',
            durable=True,
        )
        self.submission_queue = await self.channel.declare_queue(
            name='submission.queue',
            durable=True,
        )

    async def _bind_queues(self) -> None:
        await self.lesson_queue.bind(
            self.lesson_exchange,
            routing_key='lesson.#',
        )
        await self.submission_queue.bind(
            self.submission_exchange,
            routing_key='submission.created.#',
        )
