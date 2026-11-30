"""Variant-specific client fixtures.

The generator renames ``NasAdsClient`` to ``NasAdsSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.nasads import NasAdsClient


@pytest.fixture
async def client(settings):
    async with NasAdsClient(settings=settings) as nasads_client:
        yield nasads_client
