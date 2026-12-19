"""Typed configuration and path helpers."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, cast


class ConfigError(ValueError):
    """Raised when a project configuration file is missing or invalid."""


def project_root() -> Path:
    """Return the repository root, allowing an explicit override for tests."""
    override = os.environ.get("DEMAND_FORECASTING_ROOT")
    if override:
        return Path(override).resolve()
    return Path(__file__).resolve().parents[2]


def load_json(path: Path) -> dict[str, Any]:
    """Load a JSON object from disk."""
    try:
        with path.open(encoding="utf-8") as handle:
            raw = json.load(handle)
    except OSError as exc:
        raise ConfigError(f"cannot read configuration {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"invalid JSON in {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigError(f"expected a JSON object in {path}")
    return cast(dict[str, Any], raw)


def load_config(name: str = "data", root: Path | None = None) -> dict[str, Any]:
    """Load one named configuration from ``configs/<name>.json``."""
    base = root if root is not None else project_root()
    return load_json(base / "configs" / f"{name}.json")
