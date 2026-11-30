"""Variant-specific client fixtures.

The generator renames ``HalClient`` to ``HalSyncClient`` in the generated
``tests/_sync`` twin, so each variant builds its own client.
"""

import pytest

from bibliofabric.hal import HalClient


@pytest.fixture
async def client(settings):
    async with HalClient(settings=settings) as hal_client:
        yield hal_client
