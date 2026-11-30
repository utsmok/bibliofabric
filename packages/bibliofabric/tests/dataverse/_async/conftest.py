"""Variant-specific client fixtures.

The generator renames ``DataverseClient`` to ``DataverseSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.dataverse import DataverseClient


@pytest.fixture
async def client(settings):
    async with DataverseClient(settings=settings) as dataverse_client:
        yield dataverse_client
