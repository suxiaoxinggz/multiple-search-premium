"""Serper Google Search Provider."""
from __future__ import annotations

from providers import BaseProvider
from core.types import SearchResult


class SerperProvider(BaseProvider):
    NAME = "serper"
    ENDPOINT = "https://google.serper.dev/search"
    METHOD = "POST"
    ENV_VAR = "SERPER_API_KEYS"

    def build_headers(self, key: str) -> dict:
        return {
            "X-API-KEY": key,
            "Content-Type": "application/json",
        }

    def build_request(self, query: str, **kwargs) -> dict:
        body: dict = {"q": query, "num": kwargs.get("max_results", 10)}

        # country / language
        gl = kwargs.get("country")
        if gl:
            body["gl"] = gl
        hl = kwargs.get("language")
        if hl:
            body["hl"] = hl

        # page number
        page = kwargs.get("page")
        if page:
            body["page"] = page

        return body

    def parse_response(self, data: dict, **kwargs) -> list[SearchResult]:
        results: list[SearchResult] = []
        for item in data.get("organic", []):
            position = item.get("position", 1)
            results.append(SearchResult(
                title=item.get("title", ""),
                url=item.get("link", ""),
                snippet=item.get("snippet", ""),
                source=self.NAME,
                score=1.0 / max(position, 1),
                provider_score=1.0 / max(position, 1),
                position=position,
                published_date=item.get("date"),
            ))
        return results
