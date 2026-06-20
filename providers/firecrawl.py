"""Firecrawl v2 Search Provider."""
from __future__ import annotations

from providers import BaseProvider
from core.types import SearchResult


class FirecrawlProvider(BaseProvider):
    NAME = "firecrawl"
    ENDPOINT = "https://api.firecrawl.dev/v2/search"
    METHOD = "POST"
    ENV_VAR = "FIRECRAWL_API_KEYS"

    def build_headers(self, key: str) -> dict:
        return {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }

    def build_request(self, query: str, **kwargs) -> dict:
        body: dict = {"query": query, "limit": kwargs.get("max_results", 10)}

        # sources: transform string array to object array for v2 API
        # e.g. ["web", "news"] -> [{"type": "web"}, {"type": "news"}]
        sources = kwargs.get("sources")
        if sources:
            if isinstance(sources, list) and sources and isinstance(sources[0], str):
                body["sources"] = [{"type": s} for s in sources]
            else:
                body["sources"] = sources  # already in object format

        # categories: transform string array to object array for v2 API
        # e.g. ["github", "research"] -> [{"type": "github"}, {"type": "research"}]
        categories = kwargs.get("categories")
        if categories:
            if isinstance(categories, list) and categories and isinstance(categories[0], str):
                body["categories"] = [{"type": c} for c in categories]
            else:
                body["categories"] = categories  # already in object format

        # tbs: top-level time filter (qdr:h, qdr:d, qdr:w, qdr:m, qdr:y)
        time_range = kwargs.get("time_range")
        if time_range:
            tbs_map = {"day": "qdr:d", "week": "qdr:w", "month": "qdr:m", "year": "qdr:y"}
            tbs = tbs_map.get(time_range, time_range)
            body["tbs"] = tbs

        # location: top-level string
        location = kwargs.get("location")
        if location:
            body["location"] = location

        # scrapeOptions for full content
        if kwargs.get("include_content"):
            body["scrapeOptions"] = {
                "formats": ["markdown"],
                "onlyMainContent": True,
            }

        return body

    def parse_response(self, data: dict, **kwargs) -> list[SearchResult]:
        results: list[SearchResult] = []
        data_block = data.get("data", data)

        # web results
        web_items = data_block.get("web", [])
        for idx, item in enumerate(web_items):
            pos_score = 1.0 / max(idx + 1, 1)
            results.append(SearchResult(
                title=item.get("title", ""),
                url=item.get("url", ""),
                snippet=item.get("description", ""),
                source=self.NAME,
                score=pos_score,
                provider_score=pos_score,
                position=idx + 1,
                full_content=item.get("markdown"),
                language=item.get("language"),
            ))

        # news results
        news_items = data_block.get("news", [])
        for idx, item in enumerate(news_items):
            pos_score = 1.0 / max(idx + 1, 1)
            results.append(SearchResult(
                title=item.get("title", ""),
                url=item.get("url", ""),
                snippet=item.get("snippet", item.get("description", "")),
                source=self.NAME,
                score=pos_score,
                provider_score=pos_score,
                position=idx + 1,
                published_date=item.get("date"),
            ))

        return results
