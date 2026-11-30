"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.clinicaltrials import ClinicalTrialsSettings

BASE_URL = "https://clinicaltrials.gov/api/v2"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries."""
    return ClinicalTrialsSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )


def envelope(
    records: list, *, total_count: int | None = None, next_page_token: str | None = None
) -> dict:
    """Build a ClinicalTrials.gov search envelope."""
    body: dict = {"studies": records}
    if total_count is not None:
        body["totalCount"] = total_count
    if next_page_token is not None:
        body["nextPageToken"] = next_page_token
    return body


def study(nct_id: str = "NCT00841061", **fields) -> dict:
    """Minimal study record that validates against the model."""
    record = {
        "protocolSection": {
            "identificationModule": {
                "nctId": nct_id,
                "briefTitle": f"Study {nct_id}",
            },
            "statusModule": {
                "overallStatus": "COMPLETED",
                "startDateStruct": {"date": "2002-01-01", "type": "ACTUAL"},
            },
            "conditionsModule": {"conditions": ["Anemia"]},
        },
        "hasResults": False,
    }
    record["protocolSection"]["identificationModule"].update(
        fields.pop("identificationModule", {})
    )
    record.update(fields)
    return record
