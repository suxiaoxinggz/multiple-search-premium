"""Autonomous research agent: query decomposition + multi-provider aggregation."""
from __future__ import annotations

import asyncio
import logging
import re
import time

from core import registry, router
from core.cache import LRUCache
from core.cleaner import clean_results
from core.dedup import dedup_results
from core.reranker import rerank
from core.types import SearchResult, ResearchResponse

logger = logging.getLogger(__name__)

_cache = LRUCache()

# Sub-query count by depth
_DEPTH_CONFIG = {
    "quick": 2,
    "standard": 4,
    "deep": 7,
}


def decompose_query(query: str, depth: str = "standard") -> list[str]:
    """Decompose a research query into sub-queries.

    Strategy: generate variant queries targeting different angles.
    """
    count = _DEPTH_CONFIG.get(depth, 4)
    sub_queries = [query]  # always include the original

    # Add angle variations
    words = query.split()
    if len(words) >= 3:
        # Core keywords
        sub_queries.append(" ".join(words[:4]))
    if count >= 4:
        sub_queries.append(f"{query} overview")
        sub_queries.append(f"{query} analysis")
    if count >= 6:
        sub_queries.append(f"{query} examples")
        sub_queries.append(f"{query} comparison")
    if count >= 7:
        sub_queries.append(f"{query} latest developments")

    return sub_queries[:count]


async def research(
    query: str,
    depth: str = "standard",
    max_sources: int = 5,
    max_results: int = 30,
    focus_domains: list[str] | None = None,
    time_range: str | None = None,
    language: str = "en",
) -> ResearchResponse:
    """Execute a research query with sub-query decomposition.

    Each sub-query is assigned to different provider combinations for diversity.
    All results are globally cleaned, deduped, and reranked.
    """
    start = time.time()

    # cache check
    cache_key = f"research:{depth}:{query}:{max_results}"
    cached = _cache.get(cache_key)
    if cached is not None:
        return cached

    intent = router.classify_intent(query)
    sub_queries = decompose_query(query, depth)

    # Get available providers
    available = registry.get_available()
    if not available:
        resp = ResearchResponse(
            original_query=query,
            errors=["No available providers"],
            elapsed_ms=int((time.time() - start) * 1000),
        )
        return resp

    provider_names = [p.NAME for p in available]

    # Assign providers to sub-queries (round-robin for diversity)
    tasks = []
    for i, sq in enumerate(sub_queries):
        # rotate provider list for each sub-query
        rotated = provider_names[i % len(provider_names):] + provider_names[:i % len(provider_names)]
        assigned = rotated[:max(1, max_sources // len(sub_queries) + 1)]

        for pname in assigned:
            p = registry.get_provider(pname)
            if p:
                kwargs: dict = {
                    "max_results": max(5, max_results // len(sub_queries)),
                    "language": language,
                }
                if time_range:
                    kwargs["time_range"] = time_range
                if focus_domains and pname not in ("parallelai",):
                    kwargs["include_domains"] = focus_domains
                tasks.append((sq, pname, p.search(sq, **kwargs)))

    # Execute all in parallel
    gathered = await asyncio.gather(
        *[t[2] for t in tasks], return_exceptions=True
    )

    all_results: list[SearchResult] = []
    errors: list[str] = []
    query_hit_count: dict[str, int] = {}

    for (sq, pname, _), result in zip(tasks, gathered):
        if isinstance(result, Exception):
            logger.error(f"Research: {pname}/{sq} error: {result}")
            errors.append(f"{pname}: {result}")
        else:
            for r in result:
                # track how many sub-queries each URL appears in
                query_hit_count[r.url] = query_hit_count.get(r.url, 0) + 1
            all_results.extend(result)

    # Global pipeline: clean -> dedup -> bonus for multi-hit -> rerank
    all_results = clean_results(all_results)
    all_results = dedup_results(all_results)

    # Bonus for results appearing in multiple sub-queries
    for r in all_results:
        hits = query_hit_count.get(r.url, 1)
        if hits > 1:
            r.provider_score = (r.provider_score or r.score or 0.5) + 0.1 * (hits - 1)

    all_results = rerank(all_results, query)
    all_results = all_results[:max_results]

    resp = ResearchResponse(
        original_query=query,
        sub_queries=sub_queries,
        intent=intent,
        results=all_results,
        sources_count=len(set(r.source for r in all_results)),
        elapsed_ms=int((time.time() - start) * 1000),
        errors=errors,
    )
    _cache.set(cache_key, resp)
    return resp
