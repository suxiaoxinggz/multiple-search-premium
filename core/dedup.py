"""URL deduplication with normalization."""
from __future__ import annotations

import re
from urllib.parse import urlparse, parse_qs, urlencode

from core.types import SearchResult

_TRACKING_PARAMS = re.compile(r"^(utm_|ref$|fbclid$|gclid$|msclkid$|mc_cid$|mc_eid$)")


def _normalize_url(url: str) -> str:
    """Normalize URL: remove protocol, www, trailing slash, tracking params."""
    try:
        parsed = urlparse(url)
        # remove www prefix
        host = parsed.hostname or ""
        if host.startswith("www."):
            host = host[4:]

        # remove tracking query params
        qs = parse_qs(parsed.query, keep_blank_values=False)
        filtered_qs = {k: v for k, v in qs.items() if not _TRACKING_PARAMS.match(k)}
        clean_query = urlencode(filtered_qs, doseq=True)

        # remove trailing slash from path
        path = parsed.path.rstrip("/")
        if not path:
            path = "/"

        return f"{host}{path}{'?' + clean_query if clean_query else ''}"
    except Exception:
        return url


def dedup_results(results: list[SearchResult]) -> list[SearchResult]:
    """Deduplicate results by normalized URL, keeping the highest-score version."""
    seen: dict[str, SearchResult] = {}
    for r in results:
        key = _normalize_url(r.url)
        existing = seen.get(key)
        
        if existing is None:
            seen[key] = r
        else:
            # Prioritize results with richer content/snippets (e.g., Jina vs Firecrawl)
            len_r = len(r.full_content or r.snippet or "")
            len_e = len(existing.full_content or existing.snippet or "")
            
            if len_r > len_e:
                seen[key] = r
            elif len_r == len_e and r.score > existing.score:
                seen[key] = r
                
    return list(seen.values())
