"""Variant-specific client fixtures.

The generator renames ``BaseClient`` to ``BaseSyncClient`` in the generated
``tests/_sync`` twin, so each variant builds its own client.
"""

import pytest

from bibliofabric.base import BaseClient


@pytest.fixture
async def client(settings):
    async with BaseClient(settings=settings) as base_client:
        yield base_client
