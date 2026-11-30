"""Fixture paths for the codemeta parser tests."""

from pathlib import Path

from bibliofabric.codemeta import CodemetaAgent

FIXTURES = Path(__file__).parent / "fixtures"


def load_codemeta(name: str) -> str:
    """Return the JSON text of a codemeta.json fixture."""
    return (FIXTURES / name).read_text(encoding="utf-8")


def load_cff(name: str) -> str:
    """Return the YAML text of a CITATION.cff fixture."""
    return (FIXTURES / name).read_text(encoding="utf-8")


def as_agent(value: CodemetaAgent | str | None) -> CodemetaAgent:
    """Assert the parsed agent value is an object, not a plain string."""
    assert isinstance(value, CodemetaAgent)
    return value
