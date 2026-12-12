"""Variant-specific client fixtures.

The generator renames ``OapenClient`` to ``OapenSyncClient`` in the generated
``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.oapen import OapenClient


@pytest.fixture
async def client(settings):
    async with OapenClient(settings=settings) as oapen_client:
        yield oapen_client
