"""Variant-specific client fixtures.

The generator renames ``LobidGndClient`` to ``LobidGndSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client.
"""

import pytest

from bibliofabric.lobidgnd import LobidGndClient


@pytest.fixture
async def client(settings):
    async with LobidGndClient(settings=settings) as lobidgnd_client:
        yield lobidgnd_client
