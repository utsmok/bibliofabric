"""Variant-specific client fixtures.

The generator renames ``RxivClient`` to ``RxivSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.rxiv import RxivClient


@pytest.fixture
async def client(settings):
    async with RxivClient(settings=settings) as biorxiv_client:
        yield biorxiv_client
