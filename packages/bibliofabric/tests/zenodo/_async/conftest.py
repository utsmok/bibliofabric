"""Variant-specific client fixtures.

The generator renames ``ZenodoClient`` to ``ZenodoSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.zenodo import ZenodoClient


@pytest.fixture
async def client(settings):
    async with ZenodoClient(settings=settings) as zenodo_client:
        yield zenodo_client
