"""FSR v3 MCP Server - 5 Tools for AI Search Infrastructure."""
from __future__ import annotations

import asyncio
import logging

from dotenv import load_dotenv
load_dotenv()

from fastmcp import FastMCP

from core import agent, pipeline, registry
from core.cache import LRUCache

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP("multiple-search")


def _run(coro):
    """Run an async coroutine safely, compatible with any event loop state."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    # Already in an event loop (e.g. Jupyter / FastMCP async handler)
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor() as pool:
        return pool.submit(asyncio.run, coro).result()


@mcp.tool
def search(
    query: str,
    provider: str | None = None,
    max_results: int = 10,
    time_range: str | None = None,
    topic: str | None = None,
    search_depth: str | None = None,
    country: str | None = None,
    language: str = "en",
    include_domains: list[str] | None = None,
    exclude_domains: list[str] | None = None,
    include_answer: bool = False,
    include_images: bool = False,
    include_content: bool = False,
) -> dict:
    """Search the web using a single provider.

    Args:
        query: The search query. Supports advanced operators like 'site:github.com python' or 'filetype:pdf report'.
        provider: Provider name (firecrawl/exa/tavily/serper/brave/serpapi/scrapingdog/parallelai/searxng/jina). Auto-selects if omitted.
        max_results: Maximum number of results to return.
        time_range: Time filter (day/week/month/year).
        topic: Search topic category (general/news/finance).
        search_depth: Search depth (basic/advanced/fast/ultra-fast).
        country: Country filter (full name or 2-char code depending on provider).
        language: Language code (e.g. en, zh, de).
        include_domains: Only include results from these domains.
        exclude_domains: Exclude results from these domains.
        include_answer: Include AI-generated answer summary.
        include_images: Include image results.
        include_content: Include full page content/markdown.
    """
    kwargs: dict = {}
    if time_range:
        kwargs["time_range"] = time_range
    if topic:
        kwargs["topic"] = topic
    if search_depth:
        kwargs["search_depth"] = search_depth
    if country:
        kwargs["country"] = country
    kwargs["language"] = language
    if include_domains:
        kwargs["include_domains"] = include_domains
    if exclude_domains:
        kwargs["exclude_domains"] = exclude_domains
    if include_answer:
        kwargs["include_answer"] = include_answer
    if include_images:
        kwargs["include_images"] = include_images
    if include_content:
        kwargs["include_content"] = include_content

    resp = _run(pipeline.search_single(query, provider=provider, max_results=max_results, **kwargs))
    return resp.model_dump()


@mcp.tool
def search_multi(
    query: str,
    providers: list[str] | None = None,
    max_results_per_provider: int = 5,
    max_total_results: int = 20,
    time_range: str | None = None,
    topic: str | None = None,
    country: str | None = None,
    language: str = "en",
    include_domains: list[str] | None = None,
    exclude_domains: list[str] | None = None,
    include_answer: bool = True,
    dedup: bool = True,
) -> dict:
    """Search the web using multiple providers in parallel with deduplication and reranking.

    Args:
        query: The search query. Supports advanced operators like 'site:', 'filetype:', exact match with quotes.
        providers: List of provider names. Auto-selects 2-3 if omitted. Supports: firecrawl/exa/tavily/serper/brave/serpapi/scrapingdog/parallelai/searxng/jina.
        max_results_per_provider: Max results per provider.
        max_total_results: Max total results after merging.
        time_range: Time filter (day/week/month/year).
        topic: Search topic (general/news/finance).
        country: Country filter.
        language: Language code.
        include_domains: Only include results from these domains.
        exclude_domains: Exclude results from these domains.
        include_answer: Include AI-generated answer.
        dedup: Enable URL deduplication across providers.
    """
    kwargs: dict = {}
    if time_range:
        kwargs["time_range"] = time_range
    if topic:
        kwargs["topic"] = topic
    if country:
        kwargs["country"] = country
    kwargs["language"] = language
    if include_domains:
        kwargs["include_domains"] = include_domains
    if exclude_domains:
        kwargs["exclude_domains"] = exclude_domains
    if include_answer:
        kwargs["include_answer"] = include_answer

    resp = _run(pipeline.search_multi(
        query,
        providers=providers,
        max_results_per_provider=max_results_per_provider,
        max_total_results=max_total_results,
        do_dedup=dedup,
        **kwargs,
    ))
    return resp.model_dump()


@mcp.tool
def search_research_agent(
    query: str,
    depth: str = "standard",
    max_sources: int = 5,
    max_results: int = 30,
    focus_domains: list[str] | None = None,
    time_range: str | None = None,
    language: str = "en",
) -> dict:
    """Autonomous research agent that decomposes queries into sub-queries and aggregates results from multiple providers.

    Best for complex research topics needing diverse perspectives. The agent splits your query into
    multiple angles, searches different providers for each, then deduplicates and reranks everything.

    Args:
        query: The research question or topic.
        depth: Research depth (quick/standard/deep). Quick=2 sub-queries, standard=4, deep=7.
        max_sources: Max number of providers to use (including searxng).
        max_results: Max total results to return.
        focus_domains: Focus on specific domains (e.g. arxiv.org, nature.com).
        time_range: Time filter (day/week/month/year).
        language: Language code.
    """
    resp = _run(agent.research(
        query,
        depth=depth,
        max_sources=max_sources,
        max_results=max_results,
        focus_domains=focus_domains,
        time_range=time_range,
        language=language,
    ))
    return resp.model_dump()


@mcp.tool
def list_providers() -> dict:
    """List all registered search providers with their availability status and capabilities.

    Returns a dict with provider details including name, whether API keys are configured,
    endpoint URL, pricing info, and supported capabilities.
    """
    from core.env import get_config

    config = get_config()
    providers_config = config.get("providers", {})

    result = {}
    for name in registry.get_all_names():
        p = registry.get_provider(name)
        cfg = providers_config.get(name, {})
        result[name] = {
            "available": p.available if p else False,
            "endpoint": cfg.get("endpoint", ""),
            "method": cfg.get("method", ""),
            "pricing": cfg.get("pricing", ""),
            "capabilities": cfg.get("capabilities", []),
            "timeout": cfg.get("timeout", 30),
            "rate_limit_rpm": cfg.get("rate_limit_rpm", 0),
            "notes": cfg.get("notes", ""),
        }

    return {
        "total_registered": len(result),
        "total_available": sum(1 for v in result.values() if v["available"]),
        "providers": result,
    }


@mcp.tool
def clear_cache() -> dict:
    """Clear the in-memory LRU search cache.

    Useful when you want fresh results without cached responses.
    Cache auto-expires after 10 minutes (TTL), but this forces an immediate clear.
    """
    from core.pipeline import _cache as pipeline_cache
    from core.agent import _cache as agent_cache

    pipeline_size = len(pipeline_cache)
    agent_size = len(agent_cache)

    pipeline_cache.clear()
    agent_cache.clear()

    return {
        "cleared": True,
        "pipeline_cache_entries_cleared": pipeline_size,
        "agent_cache_entries_cleared": agent_size,
        "total_cleared": pipeline_size + agent_size,
    }


if __name__ == "__main__":
    mcp.run()
