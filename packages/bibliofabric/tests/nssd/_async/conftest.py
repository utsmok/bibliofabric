"""Variant-specific client fixtures.

The generator renames ``NssdClient`` to ``NssdSyncClient`` in the generated
``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.nssd import NssdClient


@pytest.fixture
async def client(settings):
    async with NssdClient(settings=settings) as nssd_client:
        yield nssd_client
