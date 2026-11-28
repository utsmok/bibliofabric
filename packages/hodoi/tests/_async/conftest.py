"""Variant-specific client fixtures.

The generator renames ``HodoiClient`` to ``HodoiSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest
from hodoi import HodoiClient, HodoiSettings


@pytest.fixture
async def client(settings):
    async with HodoiClient(settings=settings) as doi_client:
        yield doi_client


@pytest.fixture
async def redirecting_client():
    """A client built as ``settings``, but with redirects on."""
    redirecting_settings = HodoiSettings(
        _env_file=None,
        timeout=5.0,
        connect_timeout=None,
        follow_redirects=True,
        max_retries=0,
        max_retry_wait=0.05,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        rate_limits={},
        user_agent=None,
        mailto=None,
    )
    async with HodoiClient(settings=redirecting_settings) as doi_client:
        yield doi_client
