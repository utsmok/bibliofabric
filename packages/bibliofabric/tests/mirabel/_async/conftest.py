"""Variant-specific client fixtures.

The generator renames ``MirabelClient`` to ``MirabelSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.mirabel import MirabelClient


@pytest.fixture
async def client(settings):
    async with MirabelClient(settings=settings) as mirabel_client:
        yield mirabel_client
