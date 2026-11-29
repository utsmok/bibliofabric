"""Variant-specific client fixtures.

The generator renames ``OpenAlexClient`` to ``OpenAlexSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.openalex import OpenAlexClient


@pytest.fixture
async def client(settings):
    async with OpenAlexClient(settings=settings) as openalex_client:
        yield openalex_client
