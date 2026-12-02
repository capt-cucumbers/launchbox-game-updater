import contextlib
import json
import logging
import os
import sys
import tomllib
import xml.etree.ElementTree as ET
from collections.abc import Iterable
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


# --- Platform Setup ---


def enable_ansi_utf8() -> None:
    """Enable ANSI escape sequences and UTF-8 output on Windows consoles."""
    if sys.platform != "win32":
        return
    os.system("")
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(Exception):
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]


# --- File I/O ---


def read_toml(path: str | Path | None, default: Any = None) -> Any:
    """Load data from a TOML file with specified fallback."""
    fallback = {} if default is None else default
    if not path:
        return fallback

    p = Path(path)
    if not p.exists():
        return fallback

    try:
        with p.open("rb") as f:
            return tomllib.load(f)
    except Exception as e:
        logger.error(f"Failed to read TOML from {path}: {e}")

    return fallback


def read_json(path: str | Path | None, default: Any = None) -> Any:
    """Load data from a JSON file with specified fallback."""
    fallback = {} if default is None else default
    if not path:
        return fallback

    p = Path(path)
    if not p.exists():
        return fallback

    try:
        with p.open("r", encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to read JSON from {path}: {e}")

    return fallback


# --- Data ---


def merge_dicts(
    *dicts: dict[str, Any],
    keys: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Merge multiple dictionaries, optionally filtering by the given keys."""
    result: dict[str, Any] = {}
    for d in dicts:
        if d is None:
            continue
        if keys:
            result.update({k: v for k, v in d.items() if k in keys})
        else:
            result.update(d)
    return result


# --- XML ---


def get_element_text(parent_element: ET.Element | None, tag_name: str) -> str | None:
    """Return the text content of a child XML element, or None if not found."""
    if parent_element is None:
        return None
    child_el = parent_element.find(tag_name)
    return child_el.text if child_el is not None else None
