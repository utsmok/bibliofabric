"""Variant-specific client fixtures.

The generator renames ``SignpostingClient`` to ``SignpostingSyncClient`` in
the generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.signposting import SignpostingClient


@pytest.fixture
async def client(settings):
    async with SignpostingClient(settings=settings) as signposting_client:
        yield signposting_client
