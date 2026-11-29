"""Variant-specific client fixtures.

The generator renames ``RorClient`` to ``RorSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.ror import RorClient


@pytest.fixture
async def client(settings):
    async with RorClient(settings=settings) as ror_client:
        yield ror_client
