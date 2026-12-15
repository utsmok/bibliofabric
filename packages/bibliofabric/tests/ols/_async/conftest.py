"""Variant-specific client fixtures.

The generator renames ``OlsClient`` to ``OlsSyncClient`` in the generated
``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.ols import OlsClient


@pytest.fixture
async def client(settings):
    async with OlsClient(settings=settings) as ols_client:
        yield ols_client
