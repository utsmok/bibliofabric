"""Variant-specific client fixtures.

The generator renames ``ICiteClient`` to ``ICiteSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.icite import ICiteClient


@pytest.fixture
async def client(settings):
    async with ICiteClient(settings=settings) as icite_client:
        yield icite_client
