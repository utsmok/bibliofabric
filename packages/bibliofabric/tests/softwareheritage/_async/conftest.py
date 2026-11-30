"""Variant-specific client fixtures.

The generator renames ``SoftwareHeritageClient`` to
``SoftwareHeritageSyncClient`` in the generated ``tests/_sync`` twin, so each
variant builds its own client here.
"""

import pytest

from bibliofabric.softwareheritage import SoftwareHeritageClient


@pytest.fixture
async def client(settings):
    async with SoftwareHeritageClient(settings=settings) as swh_client:
        yield swh_client
