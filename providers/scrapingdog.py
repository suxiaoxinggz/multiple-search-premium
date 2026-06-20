"""ScrapingDog Google Search Provider."""
from __future__ import annotations

import httpx

from providers import BaseProvider
from core.types import SearchResult


class ScrapingdogProvider(BaseProvider):
    NAME = "scrapingdog"
    ENDPOINT = "https://api.scrapingdog.com/google/"
    METHOD = "GET"
    ENV_VAR = "SCRAPINGDOG_API_KEYS"

    def build_headers(self, key: str) -> dict:
        return {"Accept": "application/json"}

    def build_request(self, query: str, **kwargs) -> dict:
        params: dict = {
            "query": query,
            "results": kwargs.get("max_results", 10),
            "page": kwargs.get("page", 0),
        }

        # country: 2-char ISO
        country = kwargs.get("country")
        if country:
            params["country"] = country.lower()

        # domain for local results
        domain = kwargs.get("domain")
        if domain:
            params["domain"] = domain

        # language
        language = kwargs.get("language")
        if language:
            params["language"] = language

        return params

    async def _execute(self, key: str, query: str, **kwargs) -> list[SearchResult]:
        """Override to inject api_key locally into params without mutating self."""
        params = self.build_request(query, **kwargs)
        params["api_key"] = key
        
        async with httpx.AsyncClient(timeout=self.TIMEOUT) as client:
            resp = await client.get(self.ENDPOINT, params=params)
            
        resp.raise_for_status()
        data = resp.json()
        return self.parse_response(data, query=query, **kwargs)

    def parse_response(self, data: dict, **kwargs) -> list[SearchResult]:
        results: list[SearchResult] = []
        for item in data.get("organic_results", []):
            rank = item.get("rank", 1)
            results.append(SearchResult(
                title=item.get("title", ""),
                url=item.get("link", ""),
                snippet=item.get("snippet", ""),
                source=self.NAME,
                score=1.0 / max(rank, 1),
                provider_score=1.0 / max(rank, 1),
                position=rank,
                favicon=item.get("favicon"),
            ))
        return results
