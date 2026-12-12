"""Variant-specific client fixtures.

The generator renames ``OpenStaxClient`` to ``OpenStaxSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.openstax import OpenStaxClient


@pytest.fixture
async def client(settings):
    async with OpenStaxClient(settings=settings) as openstax_client:
        yield openstax_client
