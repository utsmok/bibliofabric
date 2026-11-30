"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.inspirehep import InspireHepSettings

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries."""
    return InspireHepSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )


def envelope(records: list, *, total: int | None = None) -> dict:
    """Build an INSPIRE ``hits`` search envelope."""
    return {
        "hits": {
            "hits": records,
            "total": len(records) if total is None else total,
        },
        "links": {
            "self": "https://inspirehep.net/api/literature?size=2&page=1",
            "next": "https://inspirehep.net/api/literature?size=2&page=2",
        },
    }


def literature_hit(recid: int, **fields) -> dict:
    """Minimal literature search hit that validates against the model."""
    record = {
        "id": str(recid),
        "created": "2006-02-19T00:00:00+00:00",
        "updated": "2023-03-07T01:55:15.002338+00:00",
        "links": {
            "bibtex": f"https://inspirehep.net/api/literature/{recid}?format=bibtex"
        },
        "metadata": {
            "control_number": recid,
            "titles": [{"title": f"Record {recid}", "source": "INSPIRE"}],
            "document_type": ["article"],
            "citeable": True,
            "$schema": "https://inspirehep.net/schemas/records/hep.json",
        },
    }
    record["metadata"].update(fields)
    return record
