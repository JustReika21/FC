import json

import aio_pika


class PythonRunnerProducer:
    def __init__(self, exchange):
        self.exchange = exchange

    async def publish(self, routing_key: str, message: dict) -> None:
        message = aio_pika.Message(
            body=json.dumps(message).encode(),
            content_type='application/json',
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT
        )

        await self.exchange.publish(message, routing_key=routing_key)
