"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.pubtator import PubtatorSettings

BASE_URL = "https://www.ncbi.nlm.nih.gov/research/pubtator3-api"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


def search_envelope(results: list, *, count: int | None = None, **extra) -> dict:
    """Build a ``/search/`` envelope."""
    return {
        "results": results,
        "facets": {"facet_queries": {}, "facet_fields": {}},
        "page_size": 10,
        "current": 1,
        "count": count if count is not None else len(results),
        "total_pages": 1,
        **extra,
    }


def search_hit(pmid: str = "36092303", **fields) -> dict:
    """Minimal search hit that validates against ``SearchDocument``."""
    return {
        "_id": pmid,
        "pmid": int(pmid),
        "title": "In Alzheimer-prone brain regions, metabolism and risk-gene "
        "expression are strongly correlated",
        "journal": "Brain Commun",
        "authors": ["Ye F", "Funk Q"],
        "date": "2022-08-25T00:00:00Z",
        "doi": "10.1093/braincomms/fcac216",
        "score": 261.65,
        "text_hl": "In @DISEASE_Alzheimer_Disease <m>brain</m> regions",
        "citations": {"NLM": "Ye F. In Alzheimer-prone brain regions. 2022."},
        **fields,
    }


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries.

    Every field is explicit (and ``_env_file=None``) so exported ``PUBTATOR_``
    variables cannot change the behaviour under test.
    """
    return PubtatorSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        connect_timeout=None,
        follow_redirects=False,
        rate_limits={},
        user_agent=None,
        mailto=None,
    )
