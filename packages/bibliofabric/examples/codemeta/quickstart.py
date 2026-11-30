"""Parse software citation metadata files into typed models.

Run against the bundled fixtures:

    uv run python packages/bibliofabric/examples/codemeta/quickstart.py

Or against a directory that holds a codemeta.json and a CITATION.cff:

    uv run python packages/bibliofabric/examples/codemeta/quickstart.py /path/to/repo

The parsers are offline: they read local files only.
"""

import sys
from pathlib import Path

from bibliofabric.codemeta import (
    CffEntity,
    CffPerson,
    CodemetaAgent,
    parse_cff_file,
    parse_codemeta_file,
)

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "codemeta" / "fixtures"


def agent_name(agent: CodemetaAgent | str) -> str:
    """Render a CodeMeta agent that may be a plain string."""
    if isinstance(agent, str):
        return agent
    return agent.name or f"{agent.given_name} {agent.family_name}"


def actor_name(actor: CffPerson | CffEntity) -> str:
    """Render a CFF author, which may be an entity."""
    if isinstance(actor, CffEntity):
        return actor.name
    return f"{actor.given_names or ''} {actor.family_names or ''}".strip()


def show_codemeta(path: Path) -> None:
    record = parse_codemeta_file(path)
    print(f"{record.entity_type}: {record.name}")
    print("  version:", record.version or record.software_version)
    print("  license:", (record.license or ["?"])[0])
    for author in record.author or []:
        kind = "string" if isinstance(author, str) else author.entity_type
        print(f"  author: {agent_name(author)} ({kind})")
    for funder in record.funder or []:
        print("  funder:", agent_name(funder))


def show_cff(path: Path) -> None:
    record = parse_cff_file(path)
    print(f"{record.title} (CFF {record.cff_version})")
    print("  version:", record.version, "| doi:", record.doi)
    for actor in record.authors:
        print("  author:", actor_name(actor))
    preferred = record.preferred_citation
    if preferred is not None:
        pages = f"pp. {preferred.start}-{preferred.end}" if preferred.start else ""
        print("  preferred citation:", preferred.type, preferred.publisher, pages)


def main() -> None:
    if len(sys.argv) > 1:
        directory = Path(sys.argv[1])
        show_codemeta(directory / "codemeta.json")
        show_cff(directory / "CITATION.cff")
        return
    show_codemeta(FIXTURES / "pymap3d.json")
    show_cff(FIXTURES / "kani.yaml")


if __name__ == "__main__":
    main()
