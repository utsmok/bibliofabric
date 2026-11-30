"""Variant-specific client fixtures.

The generator renames ``InspireHepClient`` to ``InspireHepSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.inspirehep import InspireHepClient


@pytest.fixture
async def client(settings):
    async with InspireHepClient(settings=settings) as inspire_client:
        yield inspire_client
