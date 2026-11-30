"""Variant-specific client fixtures.

The generator renames ``DblpClient`` to ``DblpSyncClient`` in the generated
``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.dblp import DblpClient


@pytest.fixture
async def client(settings):
    async with DblpClient(settings=settings) as dblp_client:
        yield dblp_client
