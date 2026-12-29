"""Variant-specific client fixtures.

The generator renames ``DspaceClient`` to ``DspaceSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.dspace import DspaceClient


@pytest.fixture
async def client(settings):
    async with DspaceClient(settings=settings) as dspace_client:
        yield dspace_client
