"""Provider registry with lazy loading."""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from providers import BaseProvider

logger = logging.getLogger(__name__)

_PROVIDER_MAP: dict[str, tuple[str, str]] = {
    "firecrawl": ("providers.firecrawl", "FirecrawlProvider"),
    "exa": ("providers.exa", "ExaProvider"),
    "tavily": ("providers.tavily", "TavilyProvider"),
    "serper": ("providers.serper", "SerperProvider"),
    "brave": ("providers.brave", "BraveProvider"),
    "serpapi": ("providers.serpapi", "SerpapiProvider"),
    "scrapingdog": ("providers.scrapingdog", "ScrapingdogProvider"),
    "parallelai": ("providers.parallelai", "ParallelaiProvider"),
    "searxng": ("providers.searxng", "SearxngProvider"),
    "jina": ("providers.jina", "JinaProvider"),
}

_instances: dict[str, "BaseProvider"] = {}


def get_provider(name: str) -> "BaseProvider | None":
    """Get a provider instance by name (lazy-loaded, cached)."""
    if name in _instances:
        return _instances[name]

    info = _PROVIDER_MAP.get(name)
    if info is None:
        logger.warning(f"Unknown provider: {name}")
        return None

    module_path, class_name = info
    try:
        import importlib
        mod = importlib.import_module(module_path)
        cls = getattr(mod, class_name)
        instance = cls()
        _instances[name] = instance
        return instance
    except Exception as e:
        logger.error(f"Failed to load provider {name}: {e}")
        return None


def get_available() -> list["BaseProvider"]:
    """Return all providers that have at least one API key configured."""
    result = []
    for name in _PROVIDER_MAP:
        p = get_provider(name)
        if p and p.available:
            result.append(p)
    return result


def get_all_names() -> list[str]:
    """Return all registered provider names."""
    return list(_PROVIDER_MAP.keys())
