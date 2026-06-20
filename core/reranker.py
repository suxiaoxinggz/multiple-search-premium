"""Multi-factor reranking for search results."""
from __future__ import annotations

import re
from core.types import SearchResult

# Weights
W_PROVIDER_SCORE = 0.4
W_KEYWORD_COVERAGE = 0.3
W_CONTENT_DEPTH = 0.15
W_ENRICHMENT = 0.15


def _keyword_coverage(query: str, text: str) -> float:
    """Calculate keyword overlap between query and text."""
    query_words = set(re.findall(r"\w+", query.lower()))
    if not query_words:
        return 0.0
    text_lower = text.lower()
    matched = sum(1 for w in query_words if w in text_lower)
    return matched / len(query_words)


def _content_depth_score(snippet: str) -> float:
    """Score based on snippet length (capped at 300 chars)."""
    return min(len(snippet) / 300.0, 1.0)


def _enrichment_score(result: SearchResult) -> float:
    """Score based on presence of enriched fields."""
    score = 0.0
    if result.highlights:
        score += 0.4
    if result.summary:
        score += 0.3
    if result.published_date:
        score += 0.2
    if result.author:
        score += 0.1
    return min(score, 1.0)


def rerank(results: list[SearchResult], query: str) -> list[SearchResult]:
    """Rerank results using multi-factor scoring.

    Factors:
        1. Provider raw score (0.4)
        2. Keyword coverage in title+snippet (0.3)
        3. Content depth / snippet length (0.15)
        4. Enrichment fields bonus (0.15)
    """
    for r in results:
        # normalize provider score to 0-1
        ps = min(r.provider_score or r.score or 0.0, 1.0)

        # keyword coverage across title and snippet
        combined_text = f"{r.title} {r.snippet}"
        kc = _keyword_coverage(query, combined_text)

        # content depth
        cd = _content_depth_score(r.snippet)

        # enrichment bonus
        en = _enrichment_score(r)

        r.score = (
            W_PROVIDER_SCORE * ps
            + W_KEYWORD_COVERAGE * kc
            + W_CONTENT_DEPTH * cd
            + W_ENRICHMENT * en
        )

    # sort by score descending
    results.sort(key=lambda r: r.score, reverse=True)

    # source diversity penalty: reduce score for consecutive same-source results
    if len(results) > 1:
        prev_source = results[0].source
        for i in range(1, len(results)):
            if results[i].source == prev_source:
                results[i].score *= 0.85
            prev_source = results[i].source
        # re-sort after diversity adjustment
        results.sort(key=lambda r: r.score, reverse=True)

    return results
