"""Variant-specific client fixtures.

The generator renames ``DoajClient`` to ``DoajSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.doaj import DoajClient


@pytest.fixture
async def client(settings):
    async with DoajClient(settings=settings) as doaj_client:
        yield doaj_client
