"""Variant-specific client fixtures.

The generator renames ``ChemRxivClient`` to ``ChemRxivSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.chemrxiv import ChemRxivClient


@pytest.fixture
async def client(settings):
    async with ChemRxivClient(settings=settings) as chemrxiv_client:
        yield chemrxiv_client
