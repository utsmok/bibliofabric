"""Variant-specific client fixtures.

The generator renames ``OpenapcClient`` to ``OpenapcSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.openapc import OpenapcClient


@pytest.fixture
async def client(settings):
    async with OpenapcClient(settings=settings) as openapc_client:
        yield openapc_client
