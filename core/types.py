"""Unified data models for FSR v3."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    """A single search result normalized across all providers."""
    title: str = ""
    url: str = ""
    snippet: str = ""
    source: str = ""  # provider name
    score: float = 0.0  # final reranked score

    # optional enriched fields
    published_date: str | None = None
    author: str | None = None
    language: str | None = None
    full_content: str | None = None
    highlights: list[str] | None = None
    highlight_scores: list[float] | None = None
    summary: str | None = None
    position: int | None = None
    provider_score: float | None = None
    favicon: str | None = None
    images: list[str] | None = None
    extra_snippets: list[str] | None = None
    engine: str | None = None  # SearXNG: underlying engine (google, bing, etc.)


class SearchResponse(BaseModel):
    """Response from single or multi-provider search."""
    query: str
    intent: str = "general"
    providers_used: list[str] = Field(default_factory=list)
    total_results: int = 0
    results: list[SearchResult] = Field(default_factory=list)
    answer: str | None = None
    images: list[str] | None = None
    suggestions: list[str] | None = None  # SearXNG: related search suggestions
    elapsed_ms: int = 0
    errors: list[str] = Field(default_factory=list)


class ResearchResponse(BaseModel):
    """Response from the research agent tool."""
    original_query: str
    sub_queries: list[str] = Field(default_factory=list)
    intent: str = "general"
    results: list[SearchResult] = Field(default_factory=list)
    answer: str | None = None
    sources_count: int = 0
    elapsed_ms: int = 0
    errors: list[str] = Field(default_factory=list)
