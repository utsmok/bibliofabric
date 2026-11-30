"""Variant-specific client fixtures.

The generator renames ``PubmedClient`` to ``PubmedSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client.
"""

import pytest

from bibliofabric.pubmed import PubmedClient


@pytest.fixture
async def client(settings):
    async with PubmedClient(settings=settings) as pubmed_client:
        yield pubmed_client
