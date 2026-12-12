"""Variant-specific client fixtures.

The generator renames ``DoabClient`` to ``DoabSyncClient`` in the generated
``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.doab import DoabClient


@pytest.fixture
async def client(settings):
    async with DoabClient(settings=settings) as doab_client:
        yield doab_client
