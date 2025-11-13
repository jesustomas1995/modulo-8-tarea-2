from datetime import timedelta
import logging

import httpx
from aiobreaker import CircuitBreaker
from tenacity import AsyncRetrying, retry_if_exception_type, stop_after_attempt, wait_exponential

from .config import get_settings

logger = logging.getLogger(__name__)


class CatalogClient:
    def __init__(self) -> None:
        self._settings = get_settings()
        self._client: httpx.AsyncClient | None = None
        self._breaker = CircuitBreaker(
            fail_max=self._settings.breaker_fail_max,
            timeout_duration=timedelta(seconds=self._settings.breaker_reset_timeout),
            name="catalog-http-breaker",
        )

    async def start(self) -> None:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self._settings.catalog_base_url,
                timeout=self._settings.http_client_timeout,
            )

    async def stop(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def _request(self, method: str, url: str) -> dict:
        if self._client is None:
            raise RuntimeError("Catalog client not started")

        retryer = AsyncRetrying(
            stop=stop_after_attempt(self._settings.retry_attempts),
            wait=wait_exponential(multiplier=self._settings.retry_backoff, min=self._settings.retry_backoff, max=5),
            retry=retry_if_exception_type((httpx.HTTPError, RuntimeError)),
            reraise=True,
        )

        async for attempt in retryer:
            with attempt:
                try:
                    response = await self._breaker.call_async(self._client.request, method, url)
                    response.raise_for_status()
                    return response.json()
                except Exception as exc:  # pragma: no cover - log path
                    logger.warning("Catalog request failed (%s %s): %s", method, url, exc)
                    raise

    async def get_server(self, server_id: str) -> dict:
        return await self._request("GET", f"/servers/{server_id}")

    async def get_database(self, database_id: str) -> dict:
        return await self._request("GET", f"/databases/{database_id}")


catalog_client = CatalogClient()
