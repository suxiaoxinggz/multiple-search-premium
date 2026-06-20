---
name: "fsr-v3"
description: "Full-Stack Research v3 — MCP search infrastructure with 10 providers (Firecrawl, Exa, Tavily, Serper, Brave, SerpAPI, ScrapingDog, ParallelAI, Jina, SearXNG). 5 MCP tools: single search, multi-provider parallel search, autonomous research agent, provider listing, and cache management. Supports advanced search operators, time filters, domain filtering, AI answers, deduplication, and multi-factor reranking."
---

# FSR v3 — Full-Stack Research MCP

AI-powered search infrastructure with 10 providers, intelligent routing, and autonomous research capabilities.

## Architecture

```
Query → Classifier (intent) → Router (provider selection) → Provider(s) → Cleaner → Dedup → Reranker → Response
```

- **Intent Classification**: news / commerce / research / technical / general
- **Smart Routing**: each intent maps to preferred providers, with SearXNG as universal free fallback
- **Multi-factor Reranking**: provider score (0.4) + keyword coverage (0.3) + content depth (0.15) + enrichment (0.15)
- **Source Diversity Penalty**: consecutive same-source results get -15% score to ensure diversity

## Providers (10)

| Provider | Type | API Key | Pricing | Key Capabilities |
|----------|------|---------|---------|-----------------|
| **Firecrawl** | Web scraper | `FIRECRAWL_API_KEYS` | $83/100k | Markdown extraction, news, images |
| **Exa** | Semantic search | `EXA_API_KEYS` | $1.50/1k | Highlights, summaries, subpages |
| **Tavily** | AI search | `TAVILY_API_KEYS` | $8/1k | Direct answers, raw content, images |
| **Serper** | Google API | `SERPER_API_KEYS` | $0.30-1/1k | Google organic, knowledge graph |
| **Brave** | Independent index | `BRAVE_API_KEYS` | $5/1k | Privacy, extra snippets, freshness |
| **SerpAPI** | Google proxy | `SERPAPI_API_KEYS` | $75/5k | Google + Bing, knowledge graph |
| **ScrapingDog** | Google scraper | `SCRAPINGDOG_API_KEYS` | $0.29-1/1k | Google organic, sitelinks |
| **ParallelAI** | Deep research | `PARALLELAI_API_KEYS` | pay-per-query | Excerpts, objective-based research |
| **Jina** | Web reader | `JINA_API_KEYS` | 1M tokens/month free | Markdown extraction, search+read, grounded |
| **SearXNG** | Metasearch | None (self-hosted) | Free | 70+ engines, suggestions, no key needed |

### Provider Priority by Intent

| Intent | Preferred Providers |
|--------|-------------------|
| **general** | tavily → serper → brave → serpapi → scrapingdog → searxng |
| **news** | tavily → serper → brave → firecrawl → searxng |
| **commerce** | serper → brave → serpapi → scrapingdog → searxng |
| **research** | exa → parallelai → firecrawl → jina → tavily → searxng |
| **technical** | exa → jina → serper → firecrawl → brave → searxng |

## MCP Tools (5)

### 1. `search` — Single Provider Search

Search using one provider with full parameter control.

```
search(query, provider?, max_results?, time_range?, topic?, search_depth?,
       country?, language?, include_domains?, exclude_domains?,
       include_answer?, include_images?, include_content?)
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `query` | string | required | Search query. Supports `site:`, `filetype:`, `"exact"`, `-exclude` operators |
| `provider` | string | auto | Provider name. Auto-selects best based on intent |
| `max_results` | int | 10 | Maximum results to return |
| `time_range` | string | - | `day` / `week` / `month` / `year` |
| `topic` | string | - | `general` / `news` / `finance` |
| `search_depth` | string | - | `basic` / `advanced` (Tavily only) |
| `country` | string | - | Country filter (varies by provider) |
| `language` | string | `"en"` | Language code: `en`, `zh`, `de`, `ja`, etc. |
| `include_domains` | list[str] | - | Only results from these domains |
| `exclude_domains` | list[str] | - | Exclude results from these domains |
| `include_answer` | bool | false | Request AI-generated answer (Tavily) |
| `include_images` | bool | false | Include image results |
| `include_content` | bool | false | Include full page content/markdown |

**Example**: Find recent Python tutorials on GitHub
```json
{
  "query": "site:github.com python machine learning",
  "time_range": "month",
  "max_results": 5,
  "language": "en"
}
```

### 2. `search_multi` — Multi-Provider Parallel Search

Search multiple providers simultaneously with deduplication and reranking.

```
search_multi(query, providers?, max_results_per_provider?, max_total_results?,
             time_range?, topic?, country?, language?,
             include_domains?, exclude_domains?, include_answer?, dedup?)
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `query` | string | required | Search query with operator support |
| `providers` | list[str] | auto | Provider names. Auto-selects 2-3 by intent |
| `max_results_per_provider` | int | 5 | Max results per provider |
| `max_total_results` | int | 20 | Max total after merge |
| `time_range` | string | - | `day` / `week` / `month` / `year` |
| `topic` | string | - | `general` / `news` / `finance` |
| `country` | string | - | Country filter |
| `language` | string | `"en"` | Language code |
| `include_domains` | list[str] | - | Domain whitelist |
| `exclude_domains` | list[str] | - | Domain blacklist |
| `include_answer` | bool | false | Request AI answers |
| `dedup` | bool | true | URL deduplication across providers |

**Example**: Cross-provider news search with dedup
```json
{
  "query": "AI regulation 2025",
  "providers": ["tavily", "brave", "searxng"],
  "time_range": "week",
  "topic": "news",
  "max_total_results": 15,
  "dedup": true
}
```

### 3. `search_research_agent` — Autonomous Research Agent

Decomposes complex queries into sub-queries, searches multiple providers per angle, then globally deduplicates and reranks.

```
search_research_agent(query, depth?, max_sources?, max_results?,
                      focus_domains?, time_range?, language?)
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `query` | string | required | Research question or topic |
| `depth` | string | `"standard"` | `quick` (2 sub-queries) / `standard` (4) / `deep` (7) |
| `max_sources` | int | 5 | Max providers to use |
| `max_results` | int | 30 | Max total results |
| `focus_domains` | list[str] | - | Target specific sites (arxiv.org, nature.com) |
| `time_range` | string | - | Time filter |
| `language` | string | `"en"` | Language code |

**Example**: Deep research on quantum computing
```json
{
  "query": "quantum computing error correction advances",
  "depth": "deep",
  "focus_domains": ["arxiv.org", "nature.com", "science.org"],
  "max_results": 50,
  "time_range": "year"
}
```

### 4. `list_providers` — Provider Status

List all registered providers with availability, pricing, and capabilities.

```
list_providers()
```

Returns: total registered, total available, and per-provider details (available, endpoint, method, pricing, capabilities, timeout, rate_limit_rpm, notes).

**Use case**: Check which providers are configured and ready before searching.

### 5. `clear_cache` — Clear Search Cache

Clear the in-memory LRU cache (500 entries, 10min TTL).

```
clear_cache()
```

Returns: entries cleared from pipeline cache and agent cache.

**Use case**: Force fresh results when cached data is stale.

## Advanced Search Operators

These operators work in the `query` parameter and are passed through to providers:

| Operator | Example | Description |
|----------|---------|-------------|
| `site:` | `site:github.com python` | Search within a specific site |
| `filetype:` | `filetype:pdf report` | Filter by file type |
| `""` | `"machine learning"` | Exact phrase match |
| `-` | `python -snake` | Exclude a term |
| `OR` | `cat OR dog` | Match either term |
| `intitle:` | `intitle:tutorial python` | Title must contain term |
| `inurl:` | `inurl:docs api` | URL must contain term |

## Time Filters

| Value | Description | Providers |
|-------|-------------|-----------|
| `day` | Past 24 hours | All providers |
| `week` | Past 7 days | All providers |
| `month` | Past 30 days | All providers |
| `year` | Past 12 months | All providers |

## Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure API Keys
Copy `.env.example` to `.env` and fill in keys:
```bash
cp .env.example .env
```

Multiple keys per provider (comma-separated for load balancing):
```
TAVILY_API_KEYS=key1,key2,key3
```

### 3. SearXNG (Optional — Free, No Key)
```bash
docker run -d -p 8888:8080 searxng/searxng
export SEARXNG_BASE_URL=http://localhost:8888
```

### 4. Run MCP Server
```bash
python mcp_server.py
```

## Key Pool & Rate Management

Each provider with API keys uses a **KeyPool** with:
- **Weighted round-robin** selection (favors successful keys)
- **429 rate limit** → 60s cooling
- **5xx server error** → 30s cooling
- **3 consecutive 401/403** → key disabled permanently

## Response Format

All search tools return a `SearchResponse`:
```json
{
  "query": "original query",
  "intent": "general",
  "providers_used": ["tavily", "brave"],
  "total_results": 15,
  "results": [
    {
      "title": "Result Title",
      "url": "https://...",
      "snippet": "Relevant snippet...",
      "source": "tavily",
      "score": 0.85,
      "published_date": "2025-01-15",
      "engine": "google",
      "summary": "AI-generated answer..."
    }
  ],
  "answer": "Direct answer if available",
  "suggestions": ["related search 1", "related search 2"],
  "elapsed_ms": 1250,
  "errors": []
}
```

## Search Strategy Guide

| Goal | Recommended Tool | Parameters |
|------|-----------------|------------|
| **Quick fact lookup** | `search` | `provider: "tavily"`, `include_answer: true` |
| **Comprehensive news** | `search_multi` | `providers: ["tavily","brave","searxng"]`, `time_range: "day"` |
| **Academic research** | `search_research_agent` | `depth: "deep"`, `focus_domains: ["arxiv.org"]` |
| **Code/documentation** | `search` | `provider: "exa"`, query with `site:github.com` |
| **Shopping/commerce** | `search_multi` | `topic: "commerce"`, `providers: ["serper","brave"]` |
| **Privacy-sensitive** | `search` | `provider: "brave"` or `provider: "searxng"` |
| **Full page content** | `search` | `provider: "firecrawl"`, `include_content: true` |
| **Multi-perspective** | `search_research_agent` | `depth: "standard"`, `max_sources: 5` |

## License

MIT
