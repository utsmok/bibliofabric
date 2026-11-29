"""Variant-specific client fixtures.

The generator renames ``EuropePmcClient`` to ``EuropePmcSyncClient`` in
the generated ``tests/_sync`` twin, so each variant builds its own client.
"""

import pytest

from bibliofabric.europepmc import EuropePmcClient


@pytest.fixture
async def client(settings):
    async with EuropePmcClient(settings=settings) as europepmc_client:
        yield europepmc_client
