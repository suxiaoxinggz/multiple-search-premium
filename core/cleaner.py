"""Result cleaning: filter spam, invalid URLs, and too-short results."""
from __future__ import annotations

import re

from core.types import SearchResult

_SPAM_PATTERNS = re.compile(
    r"^(sponsored|advertisement|promoted|ad\s*-|advertisement\s*-)",
    re.IGNORECASE,
)


def clean_results(results: list[SearchResult]) -> list[SearchResult]:
    """Remove spam, invalid, and too-short results."""
    cleaned: list[SearchResult] = []
    for r in results:
        # filter spam titles
        if _SPAM_PATTERNS.match(r.title):
            continue
        # filter too-short titles
        if len(r.title) < 3:
            continue
        # filter too-short or invalid URLs
        if len(r.url) < 10:
            continue
        if not r.url.startswith(("http://", "https://")):
            continue
        cleaned.append(r)
    return cleaned
