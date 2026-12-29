"""Variant-specific client fixtures.

The generator renames ``MendeleyDataClient`` to ``MendeleyDataSyncClient`` in
the generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.mendeleydata import MendeleyDataClient

from ..conftest import BASE_URL


@pytest.fixture
async def client(settings):
    async with MendeleyDataClient(settings=settings, base_url=BASE_URL) as md_client:
        yield md_client
