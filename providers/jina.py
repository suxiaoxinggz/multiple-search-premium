"""Jina AI Search Provider."""
from __future__ import annotations

from providers import BaseProvider
from core.types import SearchResult


class JinaProvider(BaseProvider):
    NAME = "jina"
    ENDPOINT = "https://s.jina.ai/"
    METHOD = "POST"
    ENV_VAR = "JINA_API_KEYS"
    TIMEOUT = 15.0

    def build_headers(self, key: str) -> dict:
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        # Merge optional extra headers injected by _execute()
        headers.update(getattr(self, "_extra_headers", {}))
        return headers

    def build_request(self, query: str, **kwargs) -> dict:
        body: dict = {"q": query}

        # country: 2-char code (e.g. "US", "DE")
        gl = kwargs.get("country")
        if gl:
            body["gl"] = gl

        # language: 2-char code (e.g. "en", "zh")
        hl = kwargs.get("language")
        if hl:
            body["hl"] = hl

        # num: number of results (Jina default is 5; setting it may increase latency)
        num = kwargs.get("max_results")
        if num and num != 5:
            body["num"] = num

        # page: pagination offset
        page = kwargs.get("page")
        if page:
            body["page"] = page

        # location: city-level location string
        location = kwargs.get("location")
        if location:
            body["location"] = location

        return body

    async def _execute(self, key: str, query: str, **kwargs) -> list[SearchResult]:
        """Override to inject optional Jina-specific headers."""
        self._extra_headers = {}

        # X-Site: restrict search to a specific site
        site = kwargs.get("site")
        if site:
            self._extra_headers["X-Site"] = site

        # X-With-Favicons: include favicon URLs in results
        if kwargs.get("include_favicons"):
            self._extra_headers["X-With-Favicons"] = "true"

        # X-No-Cache: bypass cached results
        if kwargs.get("no_cache"):
            self._extra_headers["X-No-Cache"] = "true"

        # X-Engine: specify underlying search engine
        engine = kwargs.get("engine")
        if engine:
            self._extra_headers["X-Engine"] = engine

        # X-With-Links-Summary: append links summary section
        if kwargs.get("with_links_summary"):
            self._extra_headers["X-With-Links-Summary"] = "true"

        # X-With-Images-Summary: append images summary section
        if kwargs.get("with_images_summary"):
            self._extra_headers["X-With-Images-Summary"] = "true"

        return await super()._execute(key, query, **kwargs)

    def parse_response(self, data: dict, **kwargs) -> list[SearchResult]:
        results: list[SearchResult] = []

        # Jina returns {"code": 200, "status": 20000, "data": [...]}
        items = data.get("data", [])

        for idx, item in enumerate(items):
            pos_score = 1.0 / max(idx + 1, 1)
            results.append(SearchResult(
                title=item.get("title", ""),
                url=item.get("url", ""),
                snippet=item.get("description", ""),
                source=self.NAME,
                score=pos_score,
                provider_score=pos_score,
                position=idx + 1,
                full_content=item.get("content"),
            ))

        return results
