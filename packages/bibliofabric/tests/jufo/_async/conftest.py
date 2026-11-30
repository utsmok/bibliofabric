"""Variant-specific client fixtures.

The generator renames ``JufoClient`` to ``JufoSyncClient`` in the generated
``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.jufo import JufoClient


@pytest.fixture
async def client(settings):
    async with JufoClient(settings=settings) as jufo_client:
        yield jufo_client
