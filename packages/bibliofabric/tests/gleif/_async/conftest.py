"""Variant-specific client fixtures.

The generator renames ``GleifClient`` to ``GleifSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.gleif import GleifClient


@pytest.fixture
async def client(settings):
    async with GleifClient(settings=settings) as gleif_client:
        yield gleif_client
