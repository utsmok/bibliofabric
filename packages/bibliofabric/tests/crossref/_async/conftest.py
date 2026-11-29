"""Async-variant fixtures; ``tests/_sync`` gets the generated sync twins."""

import pytest

from bibliofabric.crossref import CrossrefClient, CrossrefSettings

from ..conftest import fixture, work, works_envelope  # noqa: F401  re-exported


@pytest.fixture
def settings() -> CrossrefSettings:
    # `_env_file=None` keeps a developer's `.env` out of the offline suite; it
    # does not hide exported environment variables, so every optional field is
    # explicit as well. `rate_limits={}` and `max_requests_per_second=None`
    # skip the pacing gate so mocked tests stay fast.
    return CrossrefSettings(
        _env_file=None,
        mailto="tester@example.org",
        plus_token=None,
        user_agent=None,
        connect_timeout=None,
        max_requests_per_second=None,
        rate_limits={},
        max_concurrency=8,
    )


@pytest.fixture
async def client(settings):
    async with CrossrefClient(settings=settings) as client:
        yield client
