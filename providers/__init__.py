"""Base provider abstract class and provider package."""
from __future__ import annotations

import abc
import logging
from typing import Any

import httpx

from core.env import load_keys
from core.keypool import KeyPool
from core.types import SearchResult

logger = logging.getLogger(__name__)


class BaseProvider(abc.ABC):
    """Abstract base class for all search providers.

    Subclasses must implement:
        - build_request(query, **kwargs) -> dict
        - build_headers(key) -> dict
        - parse_response(data, **kwargs) -> list[SearchResult]
    """

    NAME: str = ""
    ENDPOINT: str = ""
    METHOD: str = "POST"  # POST or GET
    ENV_VAR: str = ""
    TIMEOUT: float = 30.0

    def __init__(self):
        keys = load_keys(self.ENV_VAR)
        self._pool = KeyPool(keys)
        self._client: httpx.AsyncClient | None = None

    @property
    def available(self) -> bool:
        return self._pool.available

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=self.TIMEOUT)
        return self._client

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def search(self, query: str, **kwargs) -> list[SearchResult]:
        """Execute a search: acquire key -> build request -> HTTP -> parse."""
        key = self._pool.acquire()
        if key is None:
            raise RuntimeError(f"{self.NAME}: no available API keys")

        try:
            results = await self._execute(key, query, **kwargs)
            self._pool.report_success(key)
            return results
        except httpx.TimeoutException:
            self._pool.report_server_error(key)
            raise RuntimeError(f"{self.NAME}: request timed out")
        except httpx.ConnectError:
            self._pool.report_server_error(key)
            raise RuntimeError(f"{self.NAME}: connection failed")
        except httpx.HTTPStatusError as e:
            status = e.response.status_code
            print(f"[{self.NAME}] HTTP Error {status}: {e.response.text}")
            if status == 429:
                self._pool.report_rate_limit(key)
                raise RuntimeError(f"{self.NAME}: rate limited (429)")
            elif status in (401, 403):
                self._pool.report_auth_failure(key)
                raise RuntimeError(f"{self.NAME}: auth failed ({status})")
            elif 500 <= status < 600:
                self._pool.report_server_error(key)
                raise RuntimeError(f"{self.NAME}: server error ({status})")
            else:
                raise RuntimeError(f"{self.NAME}: HTTP {status}")

    async def _execute(self, key: str, query: str, **kwargs) -> list[SearchResult]:
        headers = self.build_headers(key)
        request_data = self.build_request(query, **kwargs)
        print(f"[{self.NAME}] Request data: {request_data}")

        # Create a fresh client per request to prevent "Event loop is closed" issues 
        # caused by the MCP framework lifecycle across requests.
        async with httpx.AsyncClient(timeout=self.TIMEOUT) as client:
            if self.METHOD == "GET":
                resp = await client.get(self.ENDPOINT, headers=headers, params=request_data)
            else:
                resp = await client.post(self.ENDPOINT, headers=headers, json=request_data)

        if resp.status_code != 200:
            print(f"[{self.NAME}] Response: {resp.text}")
        resp.raise_for_status()
        data = resp.json()
        print(f"[{self.NAME}] Raw data sample: {str(data)[:200]}")
        return self.parse_response(data, query=query, **kwargs)

    @abc.abstractmethod
    def build_request(self, query: str, **kwargs) -> dict:
        """Build the request body/params dict."""

    @abc.abstractmethod
    def build_headers(self, key: str) -> dict:
        """Build HTTP headers with auth."""

    @abc.abstractmethod
    def parse_response(self, data: dict, **kwargs) -> list[SearchResult]:
        """Parse the API response into SearchResult list."""
