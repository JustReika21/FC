import aio_pika
from aio_pika.abc import (
    AbstractChannel,
    AbstractExchange,
    AbstractQueue,
    AbstractRobustConnection,
    ExchangeType,
)

from profile.settings import settings


class RabbitMQ:
    def __init__(self):
        self.connection: AbstractRobustConnection | None = None
        self.channel: AbstractChannel | None = None

        self.auth_exchange: AbstractExchange | None = None

        self.auth_queue: AbstractQueue | None = None

    async def connect(self) -> None:
        self.connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        self.channel = await self.connection.channel()
        await self._declare_exchanges()
        await self._declare_queues()
        await self._bind_queues()

    async def close(self) -> None:
        if self.connection is not None and not self.connection.is_closed:
            await self.connection.close()

    async def _declare_exchanges(self) -> None:
        self.auth_exchange = await self.channel.declare_exchange(
            name='auth.events',
            type=ExchangeType.TOPIC,
            durable=True,
        )

    async def _declare_queues(self) -> None:
        self.auth_queue = await self.channel.declare_queue(
            name='profile.auth.queue',
            durable=True,
        )

    async def _bind_queues(self) -> None:
        await self.auth_queue.bind(
            self.auth_exchange,
            routing_key='user.created',
        )
