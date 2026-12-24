"""Tests for scripts/llms_txt.py.

``llms.txt`` is built from the real ``mkdocs.yml`` and ``docs/index.md``.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from scripts.llms_txt import build
from tests.test_docs_drift import MODULES

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG: dict[str, Any] = yaml.safe_load(
    (REPO_ROOT / "mkdocs.yml").read_text(encoding="utf-8")
)
SITE_URL: str = CONFIG["site_url"]


def _paths(nav: object) -> list[str]:
    """Return the page paths under one nav value, a path or a list of entries."""
    if not isinstance(nav, list):
        return [nav] if isinstance(nav, str) and nav.endswith(".md") else []
    return [path for entry in nav for path in _paths(next(iter(entry.values())))]


def _link(path: str) -> str:
    """Return the link that ``llms.txt`` must hold for one nav page."""
    if path.endswith("index.md"):
        return SITE_URL + path.removesuffix("index.md")
    return SITE_URL + path.removesuffix(".md") + "/"


TEXT = build(CONFIG, REPO_ROOT / "docs")
TOP_LEVEL: dict[str, list[str]] = {
    title: _paths(value) for entry in CONFIG["nav"] for title, value in entry.items()
}
ENTRY = re.compile(r"^- \[(.+?)\]\((https://.+?)\): (.+)$")
LINKS = re.findall(r"\]\((https://[^)]+)\)", TEXT)


def test_every_client_has_an_entry() -> None:
    """Each client module has an entry line that links to its index page."""
    for module in MODULES:
        entry = re.search(
            rf"^- \[.+\]\({re.escape(SITE_URL)}{module}/\): .+$", TEXT, re.MULTILINE
        )
        assert entry, f"no entry for {module}"


def test_every_nav_page_is_linked() -> None:
    """Each nav page has a link, or its client's index page has one.

    The Clients section has one entry per client, so a page of a client
    (`openalex/usage/works.md`) is reached through that client's entry.
    """
    for title, paths in TOP_LEVEL.items():
        for path in paths:
            client_index = f"{SITE_URL}{path.partition('/')[0]}/"
            assert _link(path) in LINKS or (
                title == "Clients" and client_index in LINKS
            ), f"no link for {path}"


def test_entry_lines_have_the_llms_txt_format() -> None:
    """Every entry line is ``- [Title](absolute URL): note``."""
    entries = [line for line in TEXT.splitlines() if line.startswith("- ")]
    assert entries
    assert all(ENTRY.fullmatch(line) for line in entries), entries


def test_layout() -> None:
    """One H1, one summary, then the four sections in order."""
    lines = TEXT.splitlines()
    assert re.findall(r"^#+ .+$", TEXT, re.MULTILINE) == [
        f"# {CONFIG['site_name']}",
        "## Start here",
        "## Core",
        "## Clients",
        "## Roadmap and monitor",
    ]
    assert lines[1] == "" and lines[2] == f"> {CONFIG['site_description']}"
    assert TEXT.endswith("\n")
