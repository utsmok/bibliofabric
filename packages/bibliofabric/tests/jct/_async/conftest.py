"""Variant-specific client fixtures.

The generator renames ``JctClient`` to ``JctSyncClient`` in the generated
``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.jct import JctClient


@pytest.fixture
async def client(settings):
    async with JctClient(settings=settings) as jct_client:
        yield jct_client
