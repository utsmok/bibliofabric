"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.osfpreprints import OsfPreprintsSettings

BASE_URL = "https://api.osf.io/v2"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / f"{name}.json").read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, no token."""
    return OsfPreprintsSettings(
        _env_file=None,
        api_key=None,
        user_agent="bibliofabric.osfpreprints/0.1.0",
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )


def envelope(records: list, *, total: int | None = None, per_page: int = 10) -> dict:
    """Build an OSF list envelope: the total lives under ``links.meta``."""
    return {
        "data": records,
        "links": {
            "first": None,
            "last": None,
            "prev": None,
            "next": None,
            "meta": {
                "total": len(records) if total is None else total,
                "per_page": per_page,
            },
        },
    }


def page_envelope(
    records: list, *, page: int, next_page: int | None, total: int, per_page: int = 100
) -> dict:
    """Build a two-page-style envelope with a numbered ``links.next``."""
    links: dict = {
        "first": None,
        "last": None,
        "prev": None,
        "next": (
            f"{BASE_URL}/preprints/?page={next_page}&page%5Bsize%5D={per_page}"
            if next_page is not None
            else None
        ),
        "meta": {"total": total, "per_page": per_page},
    }
    assert page == 1
    return {"data": records, "links": links}


def preprint_record(preprint_id: str = "muryv_v2", **attributes) -> dict:
    """Minimal raw JSON:API preprint record that validates against the model."""
    attributes.setdefault("title", f"Preprint {preprint_id}")
    attributes.setdefault("is_published", True)
    return {"id": preprint_id, "type": "preprints", "attributes": attributes}


def provider_record(provider_id: str = "osf", **attributes) -> dict:
    """Minimal raw JSON:API provider record that validates against the model."""
    attributes.setdefault("name", "Provider")
    return {"id": provider_id, "type": "preprint-providers", "attributes": attributes}


def node_record(node_id: str = "ezcuj", **attributes) -> dict:
    """Minimal raw JSON:API node record that validates against ``Project``."""
    attributes.setdefault("title", f"Project {node_id}")
    attributes.setdefault("category", "project")
    attributes.setdefault("public", True)
    return {"id": node_id, "type": "nodes", "attributes": attributes}


def file_record(file_id: str, name: str, *, kind: str = "file") -> dict:
    """Minimal raw JSON:API osfstorage record (a file, or a folder)."""
    attributes = {
        "kind": kind,
        "name": name,
        "provider": "osfstorage",
        "path": f"/{file_id}/" if kind == "folder" else f"/{file_id}",
        "materialized_path": f"/{name}",
    }
    return {"id": file_id, "type": "files", "attributes": attributes}
