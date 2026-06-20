"""Pipeline orchestration: single and multi-provider search flows."""
from __future__ import annotations

import asyncio
import logging
import time

from core import registry, router
from core.cache import LRUCache
from core.cleaner import clean_results
from core.dedup import dedup_results
from core.reranker import rerank
from core.types import SearchResult, SearchResponse

logger = logging.getLogger(__name__)

_cache = LRUCache()


async def search_single(
    query: str,
    provider: str | None = None,
    max_results: int = 10,
    **kwargs,
) -> SearchResponse:
    """Single-provider search pipeline."""
    start = time.time()

    # cache check
    cache_key = f"single:{provider or 'auto'}:{query}:{max_results}"
    cached = _cache.get(cache_key)
    if cached is not None:
        return cached

    # select provider
    if not provider:
        provider = router.select(query)
    if not provider:
        return SearchResponse(query=query, errors=["No available providers"])

    p = registry.get_provider(provider)
    if not p:
        return SearchResponse(query=query, errors=[f"Provider '{provider}' not found"])

    errors: list[str] = []
    try:
        results = await p.search(query, max_results=max_results, **kwargs)
    except Exception as e:
        logger.error(f"Provider {provider} error: {e}")
        results = []
        errors.append(str(e))

    results = clean_results(results)
    results = results[:max_results]
    intent = router.classify_intent(query)

    # extract answer from first result with a summary (Tavily/SearXNG set this)
    answer = None
    for r in results:
        if r.summary:
            answer = r.summary
            break

    resp = SearchResponse(
        query=query,
        intent=intent,
        providers_used=[provider],
        total_results=len(results),
        results=results,
        answer=answer,
        elapsed_ms=int((time.time() - start) * 1000),
        errors=errors,
    )
    _cache.set(cache_key, resp)
    return resp


async def search_multi(
    query: str,
    providers: list[str] | None = None,
    max_results_per_provider: int = 5,
    max_total_results: int = 20,
    do_dedup: bool = True,
    **kwargs,
) -> SearchResponse:
    """Multi-provider parallel search pipeline."""
    start = time.time()

    # cache check
    cache_key = f"multi:{','.join(sorted(providers or []))}:{query}:{max_total_results}"
    cached = _cache.get(cache_key)
    if cached is not None:
        return cached

    # select providers
    if not providers:
        providers = router.select_multi(query, count=3)
    if not providers:
        return SearchResponse(query=query, errors=["No available providers"])

    intent = router.classify_intent(query)

    # parallel execution
    tasks = []
    for pname in providers:
        p = registry.get_provider(pname)
        if p:
            tasks.append((pname, p.search(query, max_results=max_results_per_provider, **kwargs)))

    gathered = await asyncio.gather(*[t[1] for t in tasks], return_exceptions=True)

    all_results: list[SearchResult] = []
    errors: list[str] = []
    used: list[str] = []

    for (pname, _), result in zip(tasks, gathered):
        if isinstance(result, Exception):
            logger.error(f"Provider {pname} error: {result}")
            errors.append(f"{pname}: {result}")
        else:
            used.append(pname)
            all_results.extend(result)

    # pipeline: clean -> dedup -> rerank -> truncate
    all_results = clean_results(all_results)
    if do_dedup:
        all_results = dedup_results(all_results)
    all_results = rerank(all_results, query)
    all_results = all_results[:max_total_results]

    # extract answer from first result with a summary
    answer = None
    for r in all_results:
        if r.summary:
            answer = r.summary
            break

    resp = SearchResponse(
        query=query,
        intent=intent,
        providers_used=used,
        total_results=len(all_results),
        results=all_results,
        answer=answer,
        elapsed_ms=int((time.time() - start) * 1000),
        errors=errors,
    )
    _cache.set(cache_key, resp)
    return resp
