"""Drift tests between the docs and the repository they describe.

Two checks: the client tables in ``README.md`` and ``docs/index.md`` list
the same client modules in the same order (SITE-11), and every example
script under ``packages/bibliofabric/examples/`` has a row in the matching
section of ``docs/guide/examples.md`` and vice versa (EX-2).
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS_ROOT = REPO_ROOT / "docs"
EXAMPLES_ROOT = REPO_ROOT / "packages" / "bibliofabric" / "examples"

# Section heading in docs/guide/examples.md -> directory under examples/.
SECTION_DIRS = {
    "OpenAlex": "openalex",
    "OpenAIRE": "openaire",
    "Crossref": "crossref",
    "ROR": "ror",
    "Zenodo": "zenodo",
    "DataCite": "datacite",
    "OpenCitations": "opencitations",
    "DOI": "doi",
    "Semantic Scholar": "semanticscholar",
    "ORCID": "orcid",
    "Europe PMC": "europepmc",
    "Wikidata": "wikidata",
    "DOAJ": "doaj",
    "ISSN Portal": "issn",
    "arXiv": "arxiv",
    "bioRxiv and medRxiv": "rxiv",
}

CLIENT_COUNT = 16
_MODULE_ROW = re.compile(r"^\|\s*\[[^\]]*\]\([^)]*\)\s*\|\s*`bibliofabric\.([a-z]+)`")


def _client_modules(path: Path) -> list[str]:
    """Return the client modules of a client table row, in file order."""
    modules: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        match = _MODULE_ROW.match(line)
        if match:
            modules.append(match.group(1))
    return modules


def test_client_tables_agree() -> None:
    """README.md and docs/index.md list the same clients in the same order."""
    readme = _client_modules(REPO_ROOT / "README.md")
    docs_index = _client_modules(DOCS_ROOT / "index.md")
    assert readme, "client table in README.md not found"
    assert docs_index, "client table in docs/index.md not found"
    assert readme == docs_index
    assert len(readme) == CLIENT_COUNT


def _section(name: str, text: str) -> str:
    """Return the body of one ``## <name>`` section of the examples index."""
    start = text.index(f"## {name}\n") + len(f"## {name}\n")
    rest = text[start:]
    nxt = rest.find("\n## ")
    return rest[:nxt] if nxt != -1 else rest


def _listed_scripts(section: str) -> set[str]:
    """Return the ``<name>.py`` rows of one examples-index section."""
    return set(re.findall(r"\|\s*`([A-Za-z0-9_]+\.py)`", section))


def test_examples_index_matches_scripts() -> None:
    """Every example script has an index row, and every row has a script."""
    index = (DOCS_ROOT / "guide" / "examples.md").read_text(encoding="utf-8")
    on_disk = sorted(path.name for path in EXAMPLES_ROOT.glob("*/*.py"))
    listed: set[str] = set()
    for heading, directory in SECTION_DIRS.items():
        scripts = _listed_scripts(_section(heading, index))
        actual = {path.name for path in (EXAMPLES_ROOT / directory).glob("*.py")}
        assert scripts == actual, (
            f"{heading}: docs rows {sorted(scripts)} != disk {sorted(actual)}"
        )
        listed |= scripts
    assert listed == set(on_disk)
