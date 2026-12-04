"""Shared fixtures and payload builders used by both test variants.

The search, export, metrics, libraries, and vault payloads are documentation
samples: trimmed from the recorded responses published in the ADS developer
documentation (the `adsabs-dev-api` notebooks and the OpenAPI service files
`metrics.yaml`, `biblib.yaml`, and `vault.yaml`), with illustrative values
where the documentation names keys but not numbers. No fixture came from a
live call.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.nasads import NasAdsSettings

BASE_URL = "https://api.adsabs.harvard.edu/v1"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a documented-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries.

    Every env-readable field is explicit, so exported ``NASADS_*``
    variables cannot change what a test observes.
    """
    return NasAdsSettings(
        _env_file=None,
        api_token="test-token",
        connect_timeout=None,
        follow_redirects=False,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        user_agent=None,
        mailto=None,
    )


def search_envelope(
    docs: list[dict],
    *,
    num_found: int | None = None,
    start: int = 0,
    next_cursor_mark: str | None = None,
    highlighting: dict | None = None,
) -> dict:
    """Build a Solr search envelope like the documented answers."""
    response: dict = {
        "numFound": num_found if num_found is not None else len(docs),
        "start": start,
        "docs": docs,
    }
    if next_cursor_mark is not None:
        response["nextCursorMark"] = next_cursor_mark
    body: dict = {
        "responseHeader": {"status": 0, "QTime": 7, "params": {"wt": "json"}},
        "response": response,
    }
    if highlighting is not None:
        body["highlighting"] = highlighting
    return body


def doc(bibcode: str, title: str | None = None, **fields) -> dict:
    """Minimal record that validates against :class:`Doc`."""
    record = {"bibcode": bibcode, "id": "12345", **fields}
    if title is not None:
        record["title"] = [title]
    return record
