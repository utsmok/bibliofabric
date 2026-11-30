"""Variant-specific client fixtures.

The generator renames ``RaidClient`` to ``RaidSyncClient`` in the generated
``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.raid import RaidClient


@pytest.fixture
async def client(settings):
    async with RaidClient(settings=settings) as raid_client:
        yield raid_client
