"""Variant-specific client fixtures.

The generator renames ``PubtatorClient`` to ``PubtatorSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client.
"""

import pytest

from bibliofabric.pubtator import PubtatorClient


@pytest.fixture
async def client(settings):
    async with PubtatorClient(settings=settings) as pubtator_client:
        yield pubtator_client
