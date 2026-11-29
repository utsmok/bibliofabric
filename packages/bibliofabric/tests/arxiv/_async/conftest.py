"""Variant-specific client fixtures.

The generator renames ``ArxivClient`` to ``ArxivSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.arxiv import ArxivClient


@pytest.fixture
async def client(settings):
    async with ArxivClient(settings=settings) as arxiv_client:
        yield arxiv_client
