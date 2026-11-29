"""Variant-specific client fixtures.

The generator renames ``IssnClient`` to ``IssnSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.issn import IssnClient


@pytest.fixture
async def client(settings):
    async with IssnClient(settings=settings) as issn_client:
        yield issn_client
