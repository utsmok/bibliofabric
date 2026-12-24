"""Write the ``llms.txt`` of the docs site when MkDocs builds it.

``mkdocs.yml`` lists this file under ``hooks``, so MkDocs calls ``on_env``
during every build. The hook adds one output file, ``llms.txt``, in the
format of https://llmstxt.org: a title, a summary, and sections of
``- [Title](URL): note`` lines. The pages come from the nav and the client
entries from the client table in ``docs/index.md``, so the file cannot
drift from the site. Nothing is written under ``docs/``.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

from jinja2 import Environment
from mkdocs.config.defaults import MkDocsConfig
from mkdocs.structure.files import File, Files, InclusionLevel

# Top-level nav titles behind two sections of llms.txt.
START_HERE = (
    "Overview",
    "Quick start",
    "Using the clients",
    "Migrating",
    "Contributing",
)
ROADMAP = ("Roadmap and architecture", "Contract monitor", "Changelog")

# One row of the client table in docs/index.md.
_ROW = re.compile(
    r"^\|\s*\[([^\]]+)\]\(([^)]+)\)\s*\|\s*(`bibliofabric\.[a-z0-9]+`)"
    r"\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|",
    re.MULTILINE,
)
_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_SENTENCE_END = re.compile(r"(?<=[.!?]) (?=[A-Z`])")


def _walk(nav: list[Any], top: str | None = None) -> Iterator[tuple[str, str, str]]:
    """Yield (top-level title, page title, path) of every page in the nav."""
    for entry in nav:
        ((title, value),) = entry.items()
        if isinstance(value, list):
            yield from _walk(value, top or title)
        elif value.endswith(".md"):
            yield top or title, title, value


def _url(base: str, path: str) -> str:
    """Return the URL of one docs page on the site at ``base``."""
    directory, _, name = path.rpartition("/")
    if name != "index.md":
        return f"{base}{path.removesuffix('.md')}/"
    return f"{base}{directory}/" if directory else base


def _note(docs_dir: Path, path: str) -> str:
    """Return the first sentence of a page, with its links reduced to text."""
    text = (docs_dir / path).read_text(encoding="utf-8")
    paragraph = next(p for p in text.split("\n\n") if not p.startswith(("#", "---")))
    plain = _LINK.sub(r"\1", " ".join(paragraph.split()))
    return _SENTENCE_END.split(plain, 1)[0].removesuffix(":")


def _nav_pages(
    pages: list[tuple[str, str, str]], docs_dir: Path, titles: tuple[str, ...]
) -> list[tuple[str, str, str]]:
    """Return (title, path, note) of the pages under the given nav titles."""
    return [
        (title, path, _note(docs_dir, path))
        for top, title, path in pages
        if top in titles
    ]


def _client_rows(docs_dir: Path) -> list[tuple[str, str, str]]:
    """Return (title, index page, note) for each row of the client table."""
    index = (docs_dir / "index.md").read_text(encoding="utf-8")
    return [
        (title, path, f"Import {import_path} for {gives}. Key: {key}.")
        for title, path, import_path, gives, key in _ROW.findall(index)
    ]


def build(config: Mapping[str, Any], docs_dir: Path) -> str:
    """Return ``llms.txt`` for one site configuration."""
    base: str = config["site_url"].removesuffix("/") + "/"
    pages = list(_walk(config["nav"]))
    out = [f"# {config['site_name']}", "", f"> {config['site_description']}", ""]
    for heading, entries in (
        ("Start here", _nav_pages(pages, docs_dir, START_HERE)),
        ("Core", _nav_pages(pages, docs_dir, ("Under the hood",))),
        ("Clients", _client_rows(docs_dir)),
        ("Roadmap and monitor", _nav_pages(pages, docs_dir, ROADMAP)),
    ):
        out += [f"## {heading}", ""]
        out += [
            f"- [{title}]({_url(base, path)}): {note}" for title, path, note in entries
        ]
        out.append("")
    return "\n".join(out)


def on_env(env: Environment, *, config: MkDocsConfig, files: Files) -> None:
    """Add ``llms.txt`` to the files MkDocs writes to the site directory."""
    text = build(config, Path(config["docs_dir"]))
    files.append(
        File.generated(
            config, "llms.txt", content=text, inclusion=InclusionLevel.NOT_IN_NAV
        )
    )
