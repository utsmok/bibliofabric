"""Variant-specific client fixtures.

The generator renames ``DryadClient`` to ``DryadSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.dryad import DryadClient


@pytest.fixture
async def client(settings):
    async with DryadClient(settings=settings) as dryad_client:
        yield dryad_client
