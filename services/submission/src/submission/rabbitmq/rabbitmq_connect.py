import aio_pika
from aio_pika.abc import (
    AbstractChannel,
    AbstractExchange,
    AbstractQueue,
    AbstractRobustConnection,
    ExchangeType,
)

from submission.settings import settings


class RabbitMQ:
    def __init__(self):
        self.connection: AbstractRobustConnection | None = None
        self.channel: AbstractChannel | None = None

        self.lesson_exchange: AbstractExchange | None = None
        self.submission_exchange: AbstractExchange | None = None
        self.code_runner_exchange: AbstractExchange | None = None

        self.lesson_queue: AbstractQueue | None = None
        self.submission_queue: AbstractQueue | None = None
        self.code_runner_result_queue: AbstractQueue | None = None

    async def connect(self) -> None:
        self.connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        self.channel = await self.connection.channel(publisher_confirms=True, on_return_raises=True)
        await self._declare_exchanges()
        await self._declare_queues()
        await self._bind_queues()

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
        self.code_runner_exchange = await self.channel.declare_exchange(
            name='runner.events',
            type=ExchangeType.TOPIC,
            durable=True,
        )

    async def _declare_queues(self) -> None:
        self.lesson_queue = await self.channel.declare_queue(
            name='submission.lesson.queue',
            durable=True,
        )
        self.submission_queue = await self.channel.declare_queue(
            name='submission.queue',
            durable=True,
        )
        self.code_runner_result_queue = await self.channel.declare_queue(
            name='submission.code_runner.result.queue',
            durable=True,
        )

    async def _bind_queues(self) -> None:
        await self.lesson_queue.bind(
            self.lesson_exchange,
            routing_key='lesson.deleted',
        )
        await self.submission_queue.bind(
            self.submission_exchange,
            routing_key='submission.#',
        )
        await self.code_runner_result_queue.bind(
            self.code_runner_exchange,
            routing_key='submission.result',
        )
