"""Variant-specific client fixtures.

The generator renames ``OrcidClient`` to ``OrcidSyncClient`` in the
generated ``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.orcid import OrcidClient


@pytest.fixture
async def client(settings):
    async with OrcidClient(settings=settings) as orcid_client:
        yield orcid_client
