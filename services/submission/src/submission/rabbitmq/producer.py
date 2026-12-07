import asyncio
import json

import aio_pika
from aio_pika.abc import AbstractExchange, AbstractQueue
from aio_pika.exceptions import AMQPException, ChannelInvalidStateError

from submission.exc.exceptions import SubmissionPublicationError, SubmissionUnavailable


class SubmissionProducer:
    TIMEOUT_SECONDS = 3

    def __init__(self, exchange: AbstractExchange, queue: AbstractQueue):
        self.exchange = exchange
        self.queue = queue

    async def require_queue_capacity(self, limit: int) -> None:
        try:
            async with asyncio.timeout(self.TIMEOUT_SECONDS):
                # A robust passive lookup can return the cached declaration.
                result = await self.queue.declare(timeout=self.TIMEOUT_SECONDS)
        except (AMQPException, OSError, ChannelInvalidStateError) as exc:
            raise SubmissionUnavailable('Очередь проверки решений временно недоступна') from exc

        if not result.consumer_count:
            raise SubmissionUnavailable('Проверка решений временно недоступна')
        if result.message_count >= limit:
            raise SubmissionUnavailable('Очередь проверки решений заполнена. Попробуйте позже')

    async def publish(self, routing_key: str, message: dict, *, deadline_seconds: int | None = None) -> None:
        event = aio_pika.Message(
            body=json.dumps(message, ensure_ascii=False).encode(),
            content_type='application/json',
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            expiration=deadline_seconds,
        )

        try:
            async with asyncio.timeout(self.TIMEOUT_SECONDS):
                await self.exchange.publish(event, routing_key=routing_key, mandatory=True)
        except (AMQPException, OSError, ChannelInvalidStateError) as exc:
            raise SubmissionPublicationError('Не удалось передать решение на проверку') from exc
