import asyncio
import contextlib
import json
import logging
from contextlib import asynccontextmanager

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from .catalog_client import catalog_client
from .config import get_settings
from .database import async_session
from .models import BackupJob

logger = logging.getLogger(__name__)


class KafkaBackupWorker:
    def __init__(self) -> None:
        self._settings = get_settings()
        self._consumer: AIOKafkaConsumer | None = None
        self._producer: AIOKafkaProducer | None = None
        self._task: asyncio.Task | None = None
        self._running = asyncio.Event()

    async def start(self) -> None:
        if self._running.is_set():
            return
        await catalog_client.start()
        self._consumer = AIOKafkaConsumer(
            self._settings.kafka_backup_topic,
            bootstrap_servers=self._settings.kafka_bootstrap_servers,
            value_deserializer=lambda v: json.loads(v.decode("utf-8")),
            group_id=f"{self._settings.service_name}-group",
            enable_auto_commit=True,
        )
        self._producer = AIOKafkaProducer(
            bootstrap_servers=self._settings.kafka_bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
            client_id=self._settings.service_name,
        )
        await self._consumer.start()
        await self._producer.start()
        self._running.set()
        self._task = asyncio.create_task(self._consume_loop(), name="backup-consumer")
        logger.info("Kafka backup worker started")

    async def stop(self) -> None:
        if not self._running.is_set():
            return
        self._running.clear()
        if self._task:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
        if self._consumer:
            await self._consumer.stop()
            self._consumer = None
        if self._producer:
            await self._producer.stop()
            self._producer = None
        await catalog_client.stop()
        logger.info("Kafka backup worker stopped")

    async def _consume_loop(self) -> None:
        assert self._consumer is not None
        async for message in self._consumer:
            payload = message.value
            try:
                await self._handle_payload(payload)
            except Exception as exc:  # pragma: no cover - log path
                logger.exception("Failed to process backup payload %s: %s", payload, exc)

    async def _handle_payload(self, payload: dict) -> None:
        logger.info("Received backup request: %s", payload)
        schedule_id = payload.get("schedule_id")
        server_id = payload["server_id"]
        database_id = payload["database_id"]

        server = await catalog_client.get_server(server_id)
        database = await catalog_client.get_database(database_id)

        async with async_session() as session:
            job = BackupJob(
                schedule_id=schedule_id,
                server_id=server_id,
                database_id=database_id,
                status="running",
                log=f"Starting backup for {database['name']} on {server['name']}",
            )
            session.add(job)
            await session.commit()
            await session.refresh(job)

            # Simulate backup work
            await asyncio.sleep(1)

            job.status = "completed"
            job.log = f"Backup for database {database['name']} completed successfully."
            session.add(job)
            await session.commit()

        logger.info("Backup job %s completed", job.id)

    async def publish_backup_request(self, payload: dict) -> None:
        if self._producer is None:
            raise RuntimeError("Kafka producer not started")
        await self._producer.send_and_wait(self._settings.kafka_backup_topic, payload)


worker = KafkaBackupWorker()


@asynccontextmanager
async def lifespan(_: any) -> any:
    await worker.start()
    try:
        yield
    finally:
        await worker.stop()
