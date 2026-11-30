"""Variant-specific client fixtures.

The generator renames ``OsfPreprintsClient`` to ``OsfPreprintsSyncClient``
in the generated ``tests/_sync`` twin, so each variant builds its own
client here.
"""

import pytest

from bibliofabric.osfpreprints import OsfPreprintsClient


@pytest.fixture
async def client(settings):
    async with OsfPreprintsClient(settings=settings) as osf_client:
        yield osf_client
