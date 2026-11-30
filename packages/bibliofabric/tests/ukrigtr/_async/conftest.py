"""Variant-specific client fixtures.

The generator renames ``UkriGtrClient`` to ``UkriGtrSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client.
"""

import pytest

from bibliofabric.ukrigtr import UkriGtrClient


@pytest.fixture
async def client(settings):
    async with UkriGtrClient(settings=settings) as ukrigtr_client:
        yield ukrigtr_client
