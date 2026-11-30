"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.hkdir import HkdirSettings

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, and every
    optional field explicit so exported variables cannot leak in."""
    return HkdirSettings(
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


def journal_record(**fields) -> dict:
    """Minimal journal record shaped like a real ``hentJSONTabellData`` row."""
    record = {
        "Tidsskrift id": "478900",
        "Original tittel": "Insects",
        "Sist endret": "Nov  2 2026  7:49AM",
        "Internasjonal tittel": "Insects",
        "Aktiv": "1",
        "Print ISSN": None,
        "Online ISSN": "2075-4450",
        "Open Access": "DOAJ",
        "NPI Fagfelt": "Biovitenskap",
        "NPI Fagområde": "Realfag og teknologi",
        "Nivå 2027": "0",
        "Nivå 2026": "1",
        "Nivå 2011": None,
    }
    record.update(fields)
    return record


def publisher_record(**fields) -> dict:
    """Minimal publisher record shaped like a real table 850 row."""
    record = {
        "Forlag id": "4813",
        "Original tittel": "Universitetet i Bergen",
        "Sist endret": "18-May-2026 15:56:35",
        "Internasjonal tittel": "University of Bergen",
        "Aktiv": "1",
        "ISBN-prefix": "",
        "Url": "http://www.uib.no/",
        "Land": "Norge",
        "Nivå 2026": "0",
        "Nivå 2020": None,
    }
    record.update(fields)
    return record
