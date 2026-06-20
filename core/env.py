"""Environment variable loading and config management."""
from __future__ import annotations

import os
from pathlib import Path

import yaml

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_CONFIG_PATH = _PROJECT_ROOT / "config" / "providers.yaml"
_config_cache: dict | None = None


def load_keys(env_var: str) -> list[str]:
    """Load API keys from an environment variable (comma-separated).

    Args:
        env_var: Name of the environment variable.

    Returns:
        List of API key strings, empty list if not set.
    """
    raw = os.environ.get(env_var, "").strip()
    if not raw:
        return []
    return [k.strip() for k in raw.split(",") if k.strip()]


def get_config() -> dict:
    """Load and cache the providers.yaml configuration."""
    global _config_cache
    if _config_cache is not None:
        return _config_cache
    if _CONFIG_PATH.exists():
        with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
            _config_cache = yaml.safe_load(f) or {}
    else:
        _config_cache = {}
    return _config_cache
