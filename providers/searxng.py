"""SearXNG Provider — self-hosted metasearch engine (no API key required)."""
from __future__ import annotations

import logging
import os

import httpx

from core.types import SearchResult
from providers import BaseProvider

logger = logging.getLogger(__name__)


class SearxngProvider(BaseProvider):
    """SearXNG self-hosted search provider.

    Unlike other providers, SearXNG does NOT require an API key.
    It only needs a base URL configured via SEARXNG_BASE_URL env var.
    """

    NAME = "searxng"
    METHOD = "GET"
    ENV_VAR = "SEARXNG_BASE_URL"
    TIMEOUT = 20.0
    ENDPOINT = ""  # unused, dynamic from base_url

    def __init__(self):
        self._base_url = os.environ.get(self.ENV_VAR, "").strip().rstrip("/")
        self._client: httpx.AsyncClient | None = None
        self._last_suggestions: list[str] = []
        self._last_answer: str | None = None

    @property
    def available(self) -> bool:
        return bool(self._base_url)

    @property
    def endpoint(self) -> str:
        return f"{self._base_url}/search"

    async def search(self, query: str, **kwargs) -> list[SearchResult]:
        """Execute search — no key needed, just the base URL."""
        if not self._base_url:
            raise RuntimeError(f"{self.NAME}: no base URL configured (set SEARXNG_BASE_URL)")

        try:
            return await self._execute(query, **kwargs)
        except httpx.TimeoutException:
            raise RuntimeError(f"{self.NAME}: request timed out")
        except httpx.ConnectError:
            raise RuntimeError(f"{self.NAME}: connection failed — is SearXNG running?")
        except httpx.HTTPStatusError as e:
            status = e.response.status_code
            if status == 429:
                raise RuntimeError(f"{self.NAME}: rate limited (429)")
            elif status in (401, 403):
                raise RuntimeError(f"{self.NAME}: Forbidden ({status}) - Please ensure JSON API format is enabled in SearXNG settings.yml")
            elif 500 <= status < 600:
                raise RuntimeError(f"{self.NAME}: server error ({status})")
            else:
                raise RuntimeError(f"{self.NAME}: HTTP {status}")

    async def _execute(self, query: str, **kwargs) -> list[SearchResult]:
        params = self.build_request(query, **kwargs)
        print(f"[{self.NAME}] Request data: {params}")
        
        async with httpx.AsyncClient(timeout=self.TIMEOUT) as client:
            resp = await client.get(self.endpoint, params=params)
            
        if resp.status_code != 200:
            print(f"[{self.NAME}] HTTP {resp.status_code}: {resp.text}")
        resp.raise_for_status()
        data = resp.json()
        print(f"[{self.NAME}] Raw data sample: {str(data)[:200]}")
        results = self.parse_response(data, query=query, **kwargs)

        # Extract SearXNG direct answer
        answers = data.get("answers", [])
        if answers:
            first_answer = answers[0] if isinstance(answers[0], str) else str(answers[0])
            self._last_answer = first_answer
            if results:
                results[0].summary = first_answer

        # Store suggestions
        self._last_suggestions = data.get("suggestions", [])

        return results

    def build_request(self, query: str, **kwargs) -> dict:
        params: dict = {
            "q": query,
            "format": "json",
        }

        categories = kwargs.get("categories")
        if categories:
            params["categories"] = categories if isinstance(categories, str) else ",".join(categories)

        time_range = kwargs.get("time_range")
        if time_range:
            params["time_range"] = time_range

        language = kwargs.get("language", "en")
        if language:
            params["language"] = language

        pageno = kwargs.get("pageno")
        if pageno:
            params["pageno"] = pageno

        engines = kwargs.get("engines")
        if engines:
            params["engines"] = engines if isinstance(engines, str) else ",".join(engines)

        safesearch = kwargs.get("safesearch")
        if safesearch is not None:
            params["safesearch"] = safesearch

        return params

    def build_headers(self, key: str) -> dict:
        return {"Accept": "application/json"}

    def parse_response(self, data: dict, **kwargs) -> list[SearchResult]:
        results: list[SearchResult] = []

        for item in data.get("results", []):
            url = item.get("url", "")
            title = item.get("title", "")
            snippet = item.get("content", "")

            if not url or not title:
                continue

            raw_score = item.get("score", 0.0)
            normalized_score = min(raw_score / 10.0, 1.0) if raw_score > 1 else raw_score
            engine = item.get("engine", "")

            results.append(SearchResult(
                title=title,
                url=url,
                snippet=snippet,
                source=self.NAME,
                score=normalized_score,
                provider_score=raw_score,
                published_date=item.get("publishedDate"),
                author=item.get("author"),
                language=item.get("language"),
                engine=engine,
            ))

        return results
