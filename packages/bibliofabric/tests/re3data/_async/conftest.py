"""Variant-specific client fixtures.

The generator renames ``Re3dataClient`` to ``Re3dataSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.re3data import Re3dataClient


@pytest.fixture
async def client(settings):
    async with Re3dataClient(settings=settings) as re3data_client:
        yield re3data_client
