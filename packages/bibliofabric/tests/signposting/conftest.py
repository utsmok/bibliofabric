"""Shared fixtures used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.signposting import SignpostingSettings

FIXTURES = Path(__file__).parent / "fixtures"

#: The landing page URL the fixtures answer for.
LANDING_URL = "https://dataverse.nl/dataset.xhtml?persistentId=doi:10.34894/SRSB8I"

#: The DOI proxy URL whose redirect leads to ``LANDING_URL``.
DOI_URL = "https://doi.org/10.34894/SRSB8I"


def load_text(name: str) -> str:
    """Load a text fixture captured from a real server."""
    return (FIXTURES / name).read_text()


def load_json(name: str) -> dict | list:
    """Load a JSON fixture captured from a real server."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries.

    Every optional field is explicit, so the suite ignores ``SIGNPOSTING_``
    variables exported in the shell.
    """
    return SignpostingSettings(
        _env_file=None,
        timeout=5.0,
        connect_timeout=None,
        follow_redirects=False,
        max_retries=0,
        max_retry_wait=0.05,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        rate_limits={},
        user_agent=None,
        mailto=None,
    )
