"""Tavily Search Provider."""
from __future__ import annotations

from providers import BaseProvider
from core.types import SearchResult


class TavilyProvider(BaseProvider):
    NAME = "tavily"
    ENDPOINT = "https://api.tavily.com/search"
    METHOD = "POST"
    ENV_VAR = "TAVILY_API_KEYS"

    def build_headers(self, key: str) -> dict:
        return {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }

    def build_request(self, query: str, **kwargs) -> dict:
        body: dict = {
            "query": query,
            "max_results": kwargs.get("max_results", 5),
        }

        # search_depth: basic, advanced, fast, ultra-fast
        search_depth = kwargs.get("search_depth")
        if search_depth in ("basic", "advanced", "fast", "ultra-fast"):
            body["search_depth"] = search_depth

        # topic: general/news/finance
        topic = kwargs.get("topic")
        if topic:
            body["topic"] = topic

        # time_range: day/week/month/year
        time_range = kwargs.get("time_range")
        if time_range:
            body["time_range"] = time_range

        # date filters
        if kwargs.get("start_date"):
            body["start_date"] = kwargs["start_date"]
        if kwargs.get("end_date"):
            body["end_date"] = kwargs["end_date"]

        # include options
        include_answer = kwargs.get("include_answer", False)
        if include_answer:
            body["include_answer"] = include_answer

        if kwargs.get("include_images"):
            body["include_images"] = True

        if kwargs.get("include_content"):
            body["include_raw_content"] = True

        if kwargs.get("include_favicon"):
            body["include_favicon"] = True

        if kwargs.get("include_usage"):
            body["include_usage"] = True

        # chunks_per_source (1-3, advanced only)
        chunks = kwargs.get("chunks_per_source")
        if chunks and search_depth == "advanced":
            body["chunks_per_source"] = chunks

        # domain filters
        if kwargs.get("include_domains"):
            body["include_domains"] = kwargs["include_domains"]
        if kwargs.get("exclude_domains"):
            body["exclude_domains"] = kwargs["exclude_domains"]

        # country: full lowercase name
        country = kwargs.get("country")
        if country:
            body["country"] = country.lower()

        return body

    def parse_response(self, data: dict, **kwargs) -> list[SearchResult]:
        results: list[SearchResult] = []
        for item in data.get("results", []):
            results.append(SearchResult(
                title=item.get("title", ""),
                url=item.get("url", ""),
                snippet=item.get("content", ""),
                source=self.NAME,
                score=item.get("score", 0.0),
                provider_score=item.get("score", 0.0),
                full_content=item.get("raw_content"),
                published_date=item.get("published_date"),
                favicon=item.get("favicon"),
                images=item.get("images"),
            ))

        # Extract Tavily's direct answer and attach to first result's summary
        answer = data.get("answer")
        if answer and results:
            results[0].summary = answer

        return results
