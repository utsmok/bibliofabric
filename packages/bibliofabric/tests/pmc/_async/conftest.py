"""Variant-specific client fixtures.

The generator renames ``PmcClient`` to ``PmcSyncClient`` in the generated
``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.pmc import PmcClient


@pytest.fixture
async def client(settings):
    async with PmcClient(settings=settings) as pmc_client:
        yield pmc_client
