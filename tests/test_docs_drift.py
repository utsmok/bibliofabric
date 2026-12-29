"""Drift tests between the docs and the repository they describe.

Five checks: the client tables in ``README.md``, ``docs/index.md``, the
``AGENTS.md`` client table, and ``docs/roadmap/wave-1-libraries.md`` list
the same client modules (SITE-11); every example script under
``packages/bibliofabric/examples/`` has a row in the matching section of
``docs/guide/examples.md`` and vice versa (EX-2); every keyword argument
in a ``docs/<module>/`` code block is accepted by the documented method;
and the same keyword check runs over the ``docs/bibliofabric/`` and
``docs/guide/`` pages.
"""

from __future__ import annotations

import ast
import functools
import importlib
import inspect
import re
from pathlib import Path

from bibliofabric_monitor.registry import discover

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
    "ClinicalTrials.gov": "clinicaltrials",
    "INSPIRE-HEP": "inspirehep",
    "HAL": "hal",
    "DBLP": "dblp",
    "GLEIF": "gleif",
    "Dryad": "dryad",
    "Figshare": "figshare",
    "NIH RePORTER": "nihreporter",
    "Dataverse": "dataverse",
    "Software Heritage": "softwareheritage",
    "Open Policy Finder": "openpolicyfinder",
    "OSF Preprints": "osfpreprints",
    "Gateway to Research": "ukrigtr",
    "CORE": "core",
    "RAiD": "raid",
    "NSF Award Search": "nsfawards",
    "Mir@bel": "mirabel",
    "MeSH": "mesh",
    "Lobid-GND": "lobidgnd",
    "Identifiers.org": "identifiersdotorg",
    "HK-dir kanalregister": "hkdir",
    "Signposting": "signposting",
    "JUFO": "jufo",
    "PubMed": "pubmed",
    "re3data": "re3data",
    "VIAF": "viaf",
    "NASA ADS": "nasads",
    "BASE": "base",
    "Open Library": "openlibrary",
    "OpenAPC": "openapc",
    "JCT": "jct",
    "Open Textbook Library": "opentextbooklibrary",
    "iCite": "icite",
    "OLS": "ols",
    "DOAB": "doab",
    "OAPEN Library": "oapen",
    "OpenStax": "openstax",
    "PubTator 3": "pubtator",
    "NSSD": "nssd",
    "Yiigle": "yiigle",
    "Wanfang": "wanfang",
    "PubMed Central (PMC)": "pmc",
    "Mendeley Data": "mendeleydata",
    "Internet Archive Scholar": "internetarchivescholar",
    "PANGAEA": "pangaea",
    "Science Data Bank": "sciencedatabank",
    "DSpace 7": "dspace",
}

# Sections of the examples index whose directories are not client modules:
# heading -> directory. Kept apart from SECTION_DIRS so that MODULES (the
# client list the keyword checks walk) stays clients only.
NON_CLIENT_SECTION_DIRS = {
    "Reference checking": "references",
}

CLIENT_COUNT = 65
_MODULE_ROW = re.compile(
    r"^\|\s*\[[^\]]*\]\([^)]*\)\s*\|\s*`bibliofabric\.([a-z0-9]+)`"
)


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
    on_disk = {
        f"{path.parent.name}/{path.name}" for path in EXAMPLES_ROOT.glob("*/*.py")
    }
    listed: set[str] = set()
    for heading, directory in {**SECTION_DIRS, **NON_CLIENT_SECTION_DIRS}.items():
        scripts = _listed_scripts(_section(heading, index))
        actual = {path.name for path in (EXAMPLES_ROOT / directory).glob("*.py")}
        assert scripts == actual, (
            f"{heading}: docs rows {sorted(scripts)} != disk {sorted(actual)}"
        )
        listed |= {f"{directory}/{script}" for script in scripts}
    assert listed == on_disk


# The client modules, in the canonical order of docs/index.md.
MODULES = list(SECTION_DIRS.values())

_AGENTS_ROW = re.compile(r"^\|`([a-z0-9]+)`\|", re.MULTILINE)
_ROSTER_ROW = re.compile(r"^\|[^|]+\|\s*`bibliofabric\.([a-z0-9]+)`\s*\|", re.MULTILINE)
_CODE_BLOCK = re.compile(r"```python\n(.*?)```", re.DOTALL)


def test_client_rosters_agree() -> None:
    """AGENTS.md, docs/index.md, and the wave-1 roster list the same modules."""
    agents = _AGENTS_ROW.findall((REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8"))
    docs_index = _client_modules(DOCS_ROOT / "index.md")
    roster = _ROSTER_ROW.findall(
        (DOCS_ROOT / "roadmap" / "wave-1-libraries.md").read_text(encoding="utf-8")
    )
    assert agents, "client table in AGENTS.md not found"
    assert roster, "roster table in docs/roadmap/wave-1-libraries.md not found"
    assert sorted(agents) == sorted(docs_index) == sorted(roster)
    assert len(agents) == CLIENT_COUNT


def _client_instance(module: str):
    """Build one offline client instance for a module, or None to skip."""
    pkg = importlib.import_module(f"bibliofabric.{module}")
    exported = getattr(pkg, "__all__", ())
    client_names = [
        n for n in exported if n.endswith("Client") and not n.endswith("SyncClient")
    ]
    if len(client_names) != 1:
        return None
    client_cls = getattr(pkg, client_names[0])
    # A client whose settings need a field (DSpace needs base_url) builds on the third try.
    builds = (
        functools.partial(client_cls),
        lambda: client_cls(getattr(pkg, f"{client_names[0][:-6]}Settings")()),
        lambda: client_cls(base_url="https://example.org"),
    )
    for build in builds:
        try:
            return build()
        except Exception:
            continue
    return None


def _receiver_chain(func: ast.AST) -> tuple[str, list[str]] | None:
    """Return (base name, attribute path) for ``base.a.b`` call targets."""
    attrs: list[str] = []
    node = func
    while isinstance(node, ast.Attribute):
        attrs.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name) or not node.id.lower().endswith("client"):
        return None
    return node.id, list(reversed(attrs))


def test_documented_call_keywords_exist() -> None:
    """Keyword arguments in docs/<module>/ code blocks exist on the client."""

    instances = {module: _client_instance(module) for module in MODULES}
    problems: list[str] = []
    for module in MODULES:
        client = instances[module]
        if client is None:
            continue
        pages = sorted((DOCS_ROOT / module).rglob("*.md"))
        for page in pages:
            text = page.read_text(encoding="utf-8")
            for block in _CODE_BLOCK.findall(text):
                try:
                    tree = ast.parse(block)
                except SyntaxError:
                    continue
                for node in ast.walk(tree):
                    if not isinstance(node, ast.Call):
                        continue
                    chain = _receiver_chain(node.func)
                    if chain is None:
                        continue
                    base, parts = chain
                    try:
                        obj = client
                        for attr in parts[:-1]:
                            obj = getattr(obj, attr)
                    except Exception:
                        continue
                    where = f"{page.relative_to(REPO_ROOT)}:{node.lineno}"
                    if base == "client" and not hasattr(obj, parts[-1]):
                        problems.append(f"{where}: {'.'.join(parts)} does not exist")
                        continue
                    if any(kw.arg is None for kw in node.keywords):
                        continue
                    try:
                        method = getattr(obj, parts[-1])
                        if not callable(method):
                            continue
                        parameters = inspect.signature(method).parameters
                    except Exception:
                        continue
                    if any(
                        p.kind is inspect.Parameter.VAR_KEYWORD
                        for p in parameters.values()
                    ):
                        continue
                    unknown = [
                        kw.arg for kw in node.keywords if kw.arg not in parameters
                    ]
                    if unknown:
                        problems.append(f"{where}: {'.'.join(parts)} rejects {unknown}")
    assert not problems, "documented calls do not match the client:\n" + "\n".join(
        problems
    )


def _page_client_bindings(
    tree: ast.AST, instances: dict[str, object]
) -> dict[str, object]:
    """Map the client variables of one code block to client instances.

    Reads ``client = OpenAlexClient()`` assignments and
    ``with OpenAlexSyncClient() as client:`` items. A sync binding maps to
    the module's async instance, because the twins share method signatures.
    """
    bindings: dict[str, object] = {}

    def class_name(node: ast.AST) -> str | None:
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            return node.func.id
        return None

    def resolve(name: str) -> object | None:
        prefix = name.removesuffix("Sync")
        for instance in instances.values():
            if type(instance).__name__.startswith(prefix):
                return instance
        return None

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            target = node.targets[0] if len(node.targets) == 1 else None
            if isinstance(target, ast.Name):
                cls = class_name(node.value)
                if cls and cls.endswith("Client"):
                    instance = resolve(cls[: -len("Client")])
                    if instance is not None:
                        bindings[target.id] = instance
        elif isinstance(node, ast.withitem):
            cls = class_name(node.context_expr)
            if (
                cls
                and cls.endswith("Client")
                and isinstance(node.optional_vars, ast.Name)
            ):
                instance = resolve(cls[: -len("Client")])
                if instance is not None:
                    bindings[node.optional_vars.id] = instance
    return bindings


def test_core_and_guide_doc_keywords_exist() -> None:
    """Keyword arguments in docs/bibliofabric/ and docs/guide/ code blocks exist on the client."""
    instances = {module: _client_instance(module) for module in MODULES}
    problems: list[str] = []
    for root in (DOCS_ROOT / "bibliofabric", DOCS_ROOT / "guide"):
        for page in sorted(root.rglob("*.md")):
            text = page.read_text(encoding="utf-8")
            bindings: dict[str, object] = {}
            for block in _CODE_BLOCK.findall(text):
                try:
                    tree = ast.parse(block)
                except SyntaxError:
                    continue
                bindings.update(_page_client_bindings(tree, instances))
                for node in ast.walk(tree):
                    if not isinstance(node, ast.Call):
                        continue
                    chain = _receiver_chain(node.func)
                    if chain is None:
                        continue
                    base, parts = chain
                    if not parts or base not in bindings:
                        continue
                    obj = bindings[base]
                    try:
                        for attr in parts[:-1]:
                            obj = getattr(obj, attr)
                    except Exception:
                        continue
                    where = f"{page.relative_to(REPO_ROOT)}:{node.lineno}"
                    if not hasattr(obj, parts[-1]):
                        problems.append(f"{where}: {'.'.join(parts)} does not exist")
                        continue
                    if any(kw.arg is None for kw in node.keywords):
                        continue
                    try:
                        method = getattr(obj, parts[-1])
                        if not callable(method):
                            continue
                        parameters = inspect.signature(method).parameters
                    except Exception:
                        continue
                    if any(
                        p.kind is inspect.Parameter.VAR_KEYWORD
                        for p in parameters.values()
                    ):
                        continue
                    unknown = [
                        kw.arg for kw in node.keywords if kw.arg not in parameters
                    ]
                    if unknown:
                        problems.append(f"{where}: {'.'.join(parts)} rejects {unknown}")
    assert not problems, "documented calls do not match the client:\n" + "\n".join(
        problems
    )


# Probe citations in quirk docs: the convention the report generator links
# against (bibliofabric_monitor.report.PROBE_CITATION_PATTERN, kept in sync
# by these two constants).
_PROBE_CITATION = re.compile(
    r"probe(?:\s+id)?\s*[:=]\s*`?([a-z0-9]+\.[a-z0-9]+(?:-[a-z0-9]+)*)`?",
    re.IGNORECASE,
)


def _monitor_probe_ids() -> set[str]:
    """Every targeted probe id in the monitor registry."""
    return {probe.probe_id for spec in discover().values() for probe in spec.targeted}


def test_cited_monitor_probe_ids_exist() -> None:
    """Every probe id cited by a quirk docs page exists in the registry."""
    probe_ids = _monitor_probe_ids()
    cited = [
        (page, match.group(1))
        for page in sorted(DOCS_ROOT.glob("*/upstream-quirks.md"))
        for match in _PROBE_CITATION.finditer(page.read_text(encoding="utf-8"))
    ]
    unknown = [
        f"{page.relative_to(REPO_ROOT)} cites unknown probe id {probe_id}"
        for page, probe_id in cited
        if probe_id not in probe_ids
    ]
    assert unknown == []
