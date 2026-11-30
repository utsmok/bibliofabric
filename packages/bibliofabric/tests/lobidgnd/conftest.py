"""Shared fixtures and payload builders for the lobidgnd test variants.

Settings are built with every field explicit (and ``_env_file=None``) so
the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``_async/conftest.py`` (and its generated
``_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.lobidgnd import LobidGndSettings

BASE_URL = "https://lobid.org/gnd"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries.

    Every optional field is explicit (and ``_env_file=None``) so exported
    ``LOBIDGND_`` variables cannot change the behaviour under test.
    """
    return LobidGndSettings(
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


def search_envelope(
    records: list,
    *,
    total: int | None = None,
    offset: int = 0,
    aggregation: dict | None = None,
) -> dict:
    """Build a ``/search`` response envelope as lobid-gnd sends it."""
    return {
        "@context": "https://lobid.org/gnd/context.jsonld",
        "id": f"{BASE_URL}/search?q=*&size=100&from={offset}",
        "totalItems": len(records) if total is None else total,
        "member": records,
        "aggregation": aggregation
        if aggregation is not None
        else {
            "gndSubjectCategory.id": [],
            "type": [],
        },
    }


def compact_record(gnd_id: str = "118540238", **fields) -> dict:
    """Minimal search ``member`` record that validates against GndResource."""
    record = {
        "@context": "https://lobid.org/gnd/context.jsonld",
        "id": f"https://d-nb.info/gnd/{gnd_id}",
        "gndIdentifier": gnd_id,
        "preferredName": "Goethe, Johann Wolfgang von",
        "type": ["AuthorityResource", "DifferentiatedPerson", "Person"],
        "variantName": ["Goehte", "Goethe"],
        "sameAs": [
            {
                "id": "https://viaf.org/viaf/24605064",
                "collection": {
                    "id": "http://www.wikidata.org/entity/Q54919",
                    "abbr": "VIAF",
                    "name": "Virtual International Authority File",
                },
            }
        ],
        "describedBy": {"id": f"https://d-nb.info/gnd/{gnd_id}/about"},
    }
    record.update(fields)
    return record


def candidate(query_id: str = "q0", candidate_id: str = "118540238") -> dict:
    """Build a reconciliation answer with one candidate."""
    return {
        query_id: {
            "result": [
                {
                    "id": candidate_id,
                    "name": "Goethe, Johann Wolfgang von",
                    "score": 91.2,
                    "match": True,
                    "type": [
                        {"id": "AuthorityResource", "name": "Normdatenressource"},
                        {
                            "id": "DifferentiatedPerson",
                            "name": "Individualisierte Person",
                            "broader": [
                                {"id": "Person", "name": "Person"},
                                {
                                    "id": "AuthorityResource",
                                    "name": "Normdatenressource",
                                },
                            ],
                        },
                    ],
                }
            ]
        }
    }
