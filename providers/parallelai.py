"""Parallel AI Search Provider."""
from __future__ import annotations

from providers import BaseProvider
from core.types import SearchResult


class ParallelaiProvider(BaseProvider):
    NAME = "parallelai"
    ENDPOINT = "https://api.parallel.ai/v1/search"
    METHOD = "POST"
    ENV_VAR = "PARALLELAI_API_KEYS"

    def build_headers(self, key: str) -> dict:
        return {
            "x-api-key": key,
            "Content-Type": "application/json",
        }

    def build_request(self, query: str, **kwargs) -> dict:
        # ParallelAI uses search_queries array (1-5 queries, 3-6 words each)
        search_queries = kwargs.get("search_queries")
        if not search_queries:
            # Split the main query into keyword-style queries
            search_queries = [query[:200]]

        body: dict = {
            "search_queries": search_queries,
        }

        # objective: natural language research goal
        objective = kwargs.get("objective")
        if objective:
            body["objective"] = objective[:5000]
        else:
            body["objective"] = f"Find relevant information about: {query}"

        # mode: default "advanced"
        mode = kwargs.get("mode", "advanced")
        body["mode"] = mode

        # max_chars_total
        max_chars = kwargs.get("max_chars_total")
        if max_chars:
            body["max_chars_total"] = max_chars

        # session_id for grouping
        session_id = kwargs.get("session_id")
        if session_id:
            body["session_id"] = session_id

        return body

    def parse_response(self, data: dict, **kwargs) -> list[SearchResult]:
        results: list[SearchResult] = []
        for idx, item in enumerate(data.get("results", [])):
            excerpts = item.get("excerpts", [])
            # Join excerpts as full content, first excerpt as snippet
            snippet = excerpts[0] if excerpts else ""
            full_content = "\n\n".join(excerpts) if excerpts else ""
            pos_score = 1.0 / max(idx + 1, 1)

            results.append(SearchResult(
                title=item.get("title") or "",
                url=item.get("url", ""),
                snippet=snippet[:500],
                source=self.NAME,
                score=pos_score,
                provider_score=pos_score,
                position=idx + 1,
                full_content=full_content if full_content else None,
                published_date=item.get("publish_date"),
            ))
        return results
