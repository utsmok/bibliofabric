"""Shared fixtures and payload builders used by both test variants.

Settings are built with every field explicit (and ``_env_file=None``) so the
suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
import re
from pathlib import Path

import pytest

from bibliofabric.pmc import PmcSettings

IDCONV_ROUTE = re.compile(
    r"^https://pmc\.ncbi\.nlm\.nih\.gov/tools/idconv/api/v1/articles/"
)
"""Matches every ID Converter request; pytest-httpx compares query strings."""
OPENDATA_ROOT = re.compile(r"^https://pmc-oa-opendata\.s3\.amazonaws\.com/\?")
"""Matches every ListObjectsV2 request to the bucket root."""
OPENDATA_ORIGIN = "https://pmc-oa-opendata.s3.amazonaws.com/"
EMAIL = "s.mok@utwente.nl"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str):
    """Load a trimmed live payload from ``tests/fixtures`` (JSON or text)."""
    text = (FIXTURES / name).read_text(encoding="utf-8")
    return json.loads(text) if name.endswith(".json") else text


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, a contact address."""
    return PmcSettings(
        _env_file=None,
        email=EMAIL,
        tool="bibliofabric",
        mailto=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )


def article(requested_id: str, **fields) -> dict:
    """Build one ID Converter record; ``requested-id`` is always present."""
    record = {"requested-id": requested_id, "pmcid": requested_id}
    record.update(fields)
    return record


def miss(requested_id: str) -> dict:
    """Build the record the converter returns for an id it cannot resolve."""
    return {
        "requested-id": requested_id,
        "pmcid": requested_id,
        "status": "error",
        "errmsg": "Identifier not found in PMC",
    }


def envelope(records: list[dict], *, warnings: list[str] | None = None) -> dict:
    """Build an ID Converter ``ok`` envelope."""
    return {
        "status": "ok",
        "response-date": "2026-12-28 20:16:53",
        "request": {"warnings": warnings or [], "format": "json"},
        "records": records,
    }
