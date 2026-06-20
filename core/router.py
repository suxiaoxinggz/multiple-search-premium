"""Intent-based router for selecting providers."""
from __future__ import annotations

import re
import logging

from core import registry

logger = logging.getLogger(__name__)

# Intent classification keywords
_INTENT_PATTERNS: dict[str, list[str]] = {
    "news": ["news", "latest", "breaking", "today", "recent", "update", "announced", "report"],
    "commerce": ["buy", "price", "shop", "deal", "discount", "compare", "review", "best", "cheap"],
    "research": ["research", "paper", "study", "academic", "analysis", "survey", "journal", "arxiv"],
    "technical": ["code", "github", "documentation", "api", "tutorial", "implementation", "source"],
}

# Provider preference by intent (searxng as universal fallback — free, no key)
_INTENT_ROUTES: dict[str, list[str]] = {
    "general": ["tavily", "serper", "brave", "serpapi", "scrapingdog", "jina", "searxng"],
    "news": ["tavily", "serper", "brave", "firecrawl", "jina", "searxng"],
    "commerce": ["serper", "brave", "serpapi", "scrapingdog", "jina", "searxng"],
    "research": ["exa", "parallelai", "firecrawl", "tavily", "jina", "searxng"],
    "technical": ["exa", "serper", "firecrawl", "brave", "jina", "searxng"],
}


def classify_intent(query: str) -> str:
    """Classify search intent from query text."""
    query_lower = query.lower()
    scores: dict[str, int] = {}
    for intent, keywords in _INTENT_PATTERNS.items():
        scores[intent] = sum(1 for kw in keywords if kw in query_lower)

    best_intent = max(scores, key=scores.get, default="general")
    return best_intent if scores[best_intent] > 0 else "general"


def select(query: str) -> str:
    """Select the best single provider for a query."""
    intent = classify_intent(query)
    preferred = _INTENT_ROUTES.get(intent, _INTENT_ROUTES["general"])
    available = {p.NAME for p in registry.get_available()}

    for name in preferred:
        if name in available:
            return name

    # fallback: any available provider
    if available:
        return next(iter(available))
    return ""


def select_multi(query: str, count: int = 3) -> list[str]:
    """Select multiple providers ensuring diversity."""
    intent = classify_intent(query)
    preferred = _INTENT_ROUTES.get(intent, _INTENT_ROUTES["general"])
    available = {p.NAME for p in registry.get_available()}

    selected: list[str] = []
    for name in preferred:
        if name in available and name not in selected:
            selected.append(name)
        if len(selected) >= count:
            break

    # fill remaining from any available
    if len(selected) < count:
        for name in available:
            if name not in selected:
                selected.append(name)
            if len(selected) >= count:
                break

    return selected
