"""Variant-specific client fixtures.

The generator renames ``HkdirClient`` to ``HkdirSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.hkdir import HkdirClient


@pytest.fixture
async def client(settings):
    async with HkdirClient(settings=settings) as hkdir_client:
        yield hkdir_client
