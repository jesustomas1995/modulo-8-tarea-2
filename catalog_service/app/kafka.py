import asyncio
import json
from contextlib import asynccontextmanager

from aiokafka import AIOKafkaProducer

from .config import get_settings


class KafkaPublisher:
    def __init__(self) -> None:
        self._settings = get_settings()
        self._producer: AIOKafkaProducer | None = None
        self._lock = asyncio.Lock()

    async def start(self) -> None:
        async with self._lock:
            if self._producer is None:
                self._producer = AIOKafkaProducer(
                    bootstrap_servers=self._settings.kafka_bootstrap_servers,
                    client_id=self._settings.service_name,
                    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                )
                await self._producer.start()

    async def stop(self) -> None:
        async with self._lock:
            if self._producer is not None:
                await self._producer.stop()
                self._producer = None

    async def send(self, topic: str, payload: dict) -> None:
        if self._producer is None:
            raise RuntimeError("Kafka producer is not started")
        await self._producer.send_and_wait(topic, payload)


kafka_publisher = KafkaPublisher()


@asynccontextmanager
async def lifespan(_: any) -> any:
    await kafka_publisher.start()
    try:
        yield
    finally:
        await kafka_publisher.stop()
