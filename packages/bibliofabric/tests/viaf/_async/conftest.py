"""Variant-specific client fixtures.

The generator renames ``ViafClient`` to ``ViafSyncClient`` in the generated
``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.viaf import ViafClient


@pytest.fixture
async def client(settings):
    async with ViafClient(settings=settings) as viaf_client:
        yield viaf_client
