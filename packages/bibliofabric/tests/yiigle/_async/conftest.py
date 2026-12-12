"""Variant-specific client fixtures.

The generator renames ``YiigleClient`` to ``YiigleSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.yiigle import YiigleClient


@pytest.fixture
async def client(settings):
    async with YiigleClient(settings=settings) as yiigle_client:
        yield yiigle_client
