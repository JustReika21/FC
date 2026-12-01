import json

import aio_pika

from profile.rabbitmq.event_service import ProfileEventService
from profile.schemas.schemas import UserCreated


class ProfileDispatcher:
    def __init__(self, event_service: ProfileEventService):
        self.event_service = event_service
        self.handlers = {
            'user.created': self.handle_user_created,
        }

    async def dispatch(self, message: aio_pika.IncomingMessage) -> None:
        callback = self.handlers.get(message.routing_key)
        data = json.loads(message.body)

        if callback is None:
            return

        await callback(data)

    async def handle_user_created(self, data: dict) -> None:
        validated_data = UserCreated.model_validate(data)
        await self.event_service.create_profile(validated_data)
