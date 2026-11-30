"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.pubmed import PubmedSettings

BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


def load_fixture_text(name: str) -> str:
    """Load a raw fixture (the XML answers) as text."""
    return (FIXTURES / name).read_text()


def esearch_envelope(uids: list, *, count: str | None = None, **extra) -> dict:
    """Build an ``esearch.fcgi`` envelope."""
    return {
        "header": {"type": "esearch", "version": "0.3"},
        "esearchresult": {
            "count": count if count is not None else str(len(uids)),
            "retmax": str(len(uids)),
            "retstart": "0",
            "idlist": [str(uid) for uid in uids],
            **extra,
        },
    }


def esearch_history_envelope(
    uids: list, *, querykey: str = "1", webenv: str = "MCID_test"
) -> dict:
    """Build an ``esearch.fcgi`` envelope that used history."""
    return esearch_envelope(uids, querykey=querykey, webenv=webenv)


def esummary_envelope(records: list) -> dict:
    """Build an ``esummary.fcgi`` envelope keyed by uid."""
    uids = [str(record.get("uid")) for record in records]
    return {
        "header": {"type": "esummary", "version": "0.3"},
        "result": {
            "uids": uids,
            **{str(record.get("uid")): record for record in records},
        },
    }


def summary_record(uid: str = "43111037", **fields) -> dict:
    """Minimal docsum record that validates against ``Summary``."""
    return {
        "uid": uid,
        "pubdate": "2026 Nov 29",
        "source": "Int Immunopharmacol",
        "authors": [{"name": "Xu S", "authtype": "Author"}],
        "lastauthor": "Bi J",
        "title": "CRISPR functional screening.",
        "pubtype": ["Journal Article"],
        "articleids": [
            {"idtype": "pubmed", "idtypen": 1, "value": uid},
            {"idtype": "doi", "idtypen": 3, "value": "10.1016/j.intimp.2026.117746"},
        ],
        **fields,
    }


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, no credentials.

    Every field is explicit (and ``_env_file=None``) so exported ``PUBMED_``
    variables cannot change the behaviour under test.
    """
    return PubmedSettings(
        _env_file=None,
        api_key=None,
        tool="bibliofabric-tests",
        email=None,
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
