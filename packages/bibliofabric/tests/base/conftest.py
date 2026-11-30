"""Shared fixtures and settings used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

from pathlib import Path

import pytest

from bibliofabric.base import BaseSettings

SEARCH_URL = "https://api.base-search.net/cgi-bin/BaseHttpSearchInterface.fcgi"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> str:
    """Load a documented-response fixture as text."""
    return (FIXTURES / name).read_text()


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, no apikey.

    Every field is explicit (and ``_env_file=None``) so exported ``BASE_``
    variables cannot change the behavior under test.
    """
    return BaseSettings(
        _env_file=None,
        api_key=None,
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
