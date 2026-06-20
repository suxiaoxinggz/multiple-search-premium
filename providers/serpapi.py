"""SerpAPI Google Search Provider."""
from __future__ import annotations

from providers import BaseProvider
from core.types import SearchResult


class SerpapiProvider(BaseProvider):
    NAME = "serpapi"
    ENDPOINT = "https://serpapi.com/search.json"
    METHOD = "GET"
    ENV_VAR = "SERPAPI_API_KEYS"

    def build_headers(self, key: str) -> dict:
        return {"Accept": "application/json"}

    def build_request(self, query: str, **kwargs) -> dict:
        # api_key is passed via the search() override, stored in self._current_key
        params: dict = {
            "q": query,
            "engine": kwargs.get("engine", "google"),
            "api_key": getattr(self, "_current_key", ""),
        }

        num = kwargs.get("max_results", 10)
        if num:
            params["num"] = num

        # country
        gl = kwargs.get("country")
        if gl:
            params["gl"] = gl

        # language
        hl = kwargs.get("language")
        if hl:
            params["hl"] = hl

        # google domain
        domain = kwargs.get("google_domain")
        if domain:
            params["google_domain"] = domain

        # location
        location = kwargs.get("location")
        if location:
            params["location"] = location

        # time filter
        time_range = kwargs.get("time_range")
        if time_range:
            tbs_map = {"day": "qdr:d", "week": "qdr:w", "month": "qdr:m", "year": "qdr:y"}
            params["tbs"] = tbs_map.get(time_range, time_range)

        # pagination
        start = kwargs.get("start")
        if start:
            params["start"] = start

        return params

    async def _execute(self, key: str, query: str, **kwargs) -> list[SearchResult]:
        """Override to inject api_key into params."""
        self._current_key = key
        return await super()._execute(key, query, **kwargs)

    def parse_response(self, data: dict, **kwargs) -> list[SearchResult]:
        results: list[SearchResult] = []
        for item in data.get("organic_results", []):
            position = item.get("position", 1)
            results.append(SearchResult(
                title=item.get("title", ""),
                url=item.get("link", ""),
                snippet=item.get("snippet", ""),
                source=self.NAME,
                score=1.0 / max(position, 1),
                provider_score=1.0 / max(position, 1),
                position=position,
            ))
        return results
