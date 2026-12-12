"""Variant-specific client fixtures.

The generator renames ``WanfangClient`` to ``WanfangSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.wanfang import WanfangClient

from ..conftest import API_KEY


@pytest.fixture
async def client(settings):
    async with WanfangClient(settings=settings, api_key=API_KEY) as wanfang_client:
        yield wanfang_client
