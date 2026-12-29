"""Variant-specific client fixtures.

The generator renames ``ScienceDataBankClient`` to
``ScienceDataBankSyncClient`` in the generated ``tests/_sync`` twin, so each
variant builds its own client here.
"""

import pytest

from bibliofabric.sciencedatabank import ScienceDataBankClient


@pytest.fixture
async def client(settings):
    async with ScienceDataBankClient(settings=settings) as sdb_client:
        yield sdb_client
