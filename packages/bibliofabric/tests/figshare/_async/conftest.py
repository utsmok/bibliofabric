"""Variant-specific client fixtures.

The generator renames ``FigshareClient`` to ``FigshareSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.figshare import FigshareClient


@pytest.fixture
async def client(settings):
    async with FigshareClient(settings=settings) as figshare_client:
        yield figshare_client
