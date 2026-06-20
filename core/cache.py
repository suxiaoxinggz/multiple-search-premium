"""In-memory LRU cache with TTL."""
from __future__ import annotations

import threading
import time
from collections import OrderedDict


class LRUCache:
    """Thread-safe LRU cache with TTL expiry.

    Replaces Redis / vector_cache / index modules.
    """

    def __init__(self, max_size: int = 500, ttl: float = 600.0):
        self._max_size = max_size
        self._ttl = ttl
        self._store: OrderedDict[str, tuple[float, object]] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: str) -> object | None:
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            ts, value = entry
            if time.time() - ts > self._ttl:
                del self._store[key]
                return None
            # move to end (most recent)
            self._store.move_to_end(key)
            return value

    def set(self, key: str, value: object) -> None:
        with self._lock:
            if key in self._store:
                self._store.move_to_end(key)
                self._store[key] = (time.time(), value)
            else:
                if len(self._store) >= self._max_size:
                    self._store.popitem(last=False)  # evict LRU
                self._store[key] = (time.time(), value)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._store)
