"""Variant-specific client fixtures.

The generator renames ``PangaeaClient`` to ``PangaeaSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.pangaea import PangaeaClient


@pytest.fixture
async def client(settings):
    async with PangaeaClient(settings=settings) as pangaea_client:
        yield pangaea_client
