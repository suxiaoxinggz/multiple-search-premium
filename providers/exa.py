"""Exa AI Search Provider."""
from __future__ import annotations

from providers import BaseProvider
from core.types import SearchResult


class ExaProvider(BaseProvider):
    NAME = "exa"
    ENDPOINT = "https://api.exa.ai/search"
    METHOD = "POST"
    ENV_VAR = "EXA_API_KEYS"

    def build_headers(self, key: str) -> dict:
        return {
            "x-api-key": key,
            "Content-Type": "application/json",
        }

    def build_request(self, query: str, **kwargs) -> dict:
        # type: auto, fast, instant, deep-lite, deep, deep-reasoning
        body: dict = {
            "query": query,
            "numResults": kwargs.get("max_results", 10),
            "type": kwargs.get("search_type", "auto"),
        }

        # contents object
        include_content = kwargs.get("include_content", False)
        contents: dict = {}
        if include_content:
            contents["text"] = {"maxCharacters": 500}
            contents["highlights"] = {"maxCharacters": 800, "query": query}
            contents["summary"] = {"query": query}
        else:
            contents["text"] = True

        if kwargs.get("subpages"):
            contents["subpages"] = kwargs["subpages"]
            contents["subpageTarget"] = kwargs.get("subpage_target", "sources")

        if kwargs.get("extras"):
            contents["extras"] = kwargs["extras"]

        body["contents"] = contents

        # category filter
        category = kwargs.get("category")
        if category:
            body["category"] = category

        # date filters
        if kwargs.get("start_date"):
            body["startPublishedDate"] = kwargs["start_date"]
        if kwargs.get("end_date"):
            body["endPublishedDate"] = kwargs["end_date"]

        # domain filters
        if kwargs.get("include_domains"):
            body["includeDomains"] = kwargs["include_domains"]
        if kwargs.get("exclude_domains"):
            body["excludeDomains"] = kwargs["exclude_domains"]

        return body

    def parse_response(self, data: dict, **kwargs) -> list[SearchResult]:
        results: list[SearchResult] = []
        for item in data.get("results", []):
            highlights = item.get("highlights", [])
            highlight_scores = item.get("highlightScores", [])
            raw_score = item.get("score", 0.0)
            if highlight_scores:
                raw_score = max(highlight_scores)

            results.append(SearchResult(
                title=item.get("title", ""),
                url=item.get("url", ""),
                snippet=item.get("text", "")[:500] if item.get("text") else "",
                source=self.NAME,
                score=raw_score,
                provider_score=raw_score,
                published_date=item.get("publishedDate"),
                author=item.get("author"),
                full_content=item.get("text"),
                highlights=highlights if highlights else None,
                highlight_scores=highlight_scores if highlight_scores else None,
                summary=item.get("summary"),
            ))
        return results
