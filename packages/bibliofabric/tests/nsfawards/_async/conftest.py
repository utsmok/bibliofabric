"""Variant-specific client fixtures.

The generator renames ``NsfAwardsClient`` to ``NsfAwardsSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.nsfawards import NsfAwardsClient


@pytest.fixture
async def client(settings):
    async with NsfAwardsClient(settings=settings) as nsfawards_client:
        yield nsfawards_client
