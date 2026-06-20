"""Brave Web Search Provider."""
from __future__ import annotations

from providers import BaseProvider
from core.types import SearchResult


class BraveProvider(BaseProvider):
    NAME = "brave"
    ENDPOINT = "https://api.search.brave.com/res/v1/web/search"
    METHOD = "GET"
    ENV_VAR = "BRAVE_API_KEYS"

    def build_headers(self, key: str) -> dict:
        return {
            "X-Subscription-Token": key,
            "Accept": "application/json",
        }

    def build_request(self, query: str, **kwargs) -> dict:
        params: dict = {"q": query}

        count = kwargs.get("max_results", 10)
        params["count"] = min(count, 20)  # Brave max 20

        # country: 2-char code (e.g. "US", "DE")
        country = kwargs.get("country")
        if country:
            params["country"] = country.upper()

        language = kwargs.get("language")
        if language:
            language_lower = language.lower()
            if language_lower in ("zh", "zh-cn", "zh-hans"):
                search_lang = "zh-hans"
                ui_lang = "zh-CN"
            elif language_lower in ("zh-tw", "zh-hk", "zh-hant"):
                search_lang = "zh-hant"
                ui_lang = "zh-TW"
            elif language_lower == "en":
                search_lang = "en"
                ui_lang = "en-US"
            else:
                search_lang = language
                # If it's a 2-letter code, it might fail ui_lang validation.
                # Safe fallback is to just use 'en-US' for UI or skip it.
                ui_lang = language if "-" in language else f"{language}-{language.upper()}"
            params["search_lang"] = search_lang
            params["ui_lang"] = ui_lang

        # freshness: pd/pw/pm/py or date range
        time_range = kwargs.get("time_range")
        if time_range:
            freshness_map = {"day": "pd", "week": "pw", "month": "pm", "year": "py"}
            params["freshness"] = freshness_map.get(time_range, time_range)

        # offset for pagination
        offset = kwargs.get("offset")
        if offset:
            params["offset"] = offset

        # extra snippets (opt-in, costs more per request)
        if kwargs.get("extra_snippets"):
            params["extra_snippets"] = "true"

        return params

    def parse_response(self, data: dict, **kwargs) -> list[SearchResult]:
        results: list[SearchResult] = []
        web = data.get("web", {})
        for idx, item in enumerate(web.get("results", [])):
            extra_snips = item.get("extra_snippets")
            position = idx + 1
            pos_score = 1.0 / max(position, 1)
            results.append(SearchResult(
                title=item.get("title", ""),
                url=item.get("url", ""),
                snippet=item.get("description", ""),
                source=self.NAME,
                score=pos_score,
                provider_score=pos_score,
                position=position,
                language=item.get("language"),
                published_date=item.get("age"),
                extra_snippets=extra_snips if extra_snips else None,
            ))
        return results
