"""Multi-Key state machine with weighted round-robin selection."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from enum import Enum


class KeyState(Enum):
    ACTIVE = "active"
    COOLING = "cooling"
    DISABLED = "disabled"


@dataclass
class _KeyEntry:
    key: str
    state: KeyState = KeyState.ACTIVE
    weight: float = 1.0
    last_used: float = 0.0
    cooling_until: float = 0.0
    consecutive_auth_failures: int = 0


class KeyPool:
    """Thread-safe multi-key pool with cooling and weighted selection.

    State transitions:
        active -> cooling (on 429/5xx) -> active (after cooldown)
        active -> disabled (on 3 consecutive 401/403)
    """

    COOLING_429 = 60.0   # seconds
    COOLING_5XX = 30.0
    WEIGHT_DECAY = 0.3
    WEIGHT_BOOST = 0.1
    WEIGHT_MAX = 2.0
    AUTH_FAIL_LIMIT = 3

    def __init__(self, keys: list[str]):
        self._entries = [_KeyEntry(key=k) for k in keys]
        self._lock = threading.Lock()

    @property
    def available(self) -> bool:
        return len(self._entries) > 0

    def acquire(self) -> str | None:
        """Select the best available key via weighted round-robin.

        Returns:
            API key string, or None if no keys available.
        """
        if not self._entries:
            return None

        now = time.time()
        with self._lock:
            # promote cooling keys that have cooled down
            for e in self._entries:
                if e.state == KeyState.COOLING and now >= e.cooling_until:
                    e.state = KeyState.ACTIVE

            # filter to active keys only
            active = [e for e in self._entries if e.state == KeyState.ACTIVE]
            if not active:
                return None

            # pick highest weight, then least recently used
            best = max(active, key=lambda e: (e.weight, -e.last_used))
            best.last_used = now
            return best.key

    def report_success(self, key: str) -> None:
        """Report a successful API call."""
        with self._lock:
            entry = self._find(key)
            if entry is None:
                return
            entry.consecutive_auth_failures = 0
            entry.weight = min(entry.weight + self.WEIGHT_BOOST, self.WEIGHT_MAX)

    def report_rate_limit(self, key: str) -> None:
        """Report a 429 rate-limit response."""
        with self._lock:
            entry = self._find(key)
            if entry is None:
                return
            entry.state = KeyState.COOLING
            entry.cooling_until = time.time() + self.COOLING_429
            entry.weight = max(entry.weight - self.WEIGHT_DECAY, 0.1)

    def report_server_error(self, key: str) -> None:
        """Report a 5xx server error."""
        with self._lock:
            entry = self._find(key)
            if entry is None:
                return
            entry.state = KeyState.COOLING
            entry.cooling_until = time.time() + self.COOLING_5XX

    def report_auth_failure(self, key: str) -> None:
        """Report a 401/403 auth failure. Disables key after 3 consecutive."""
        with self._lock:
            entry = self._find(key)
            if entry is None:
                return
            entry.consecutive_auth_failures += 1
            if entry.consecutive_auth_failures >= self.AUTH_FAIL_LIMIT:
                entry.state = KeyState.DISABLED

    def _find(self, key: str) -> _KeyEntry | None:
        for e in self._entries:
            if e.key == key:
                return e
        return None
