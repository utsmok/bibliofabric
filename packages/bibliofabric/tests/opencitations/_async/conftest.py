"""Variant-specific client fixtures.

The generator renames ``OpenCitationsClient`` to ``OpenCitationsSyncClient``
in the generated ``tests/_sync`` twin, so each variant builds its own client
here.
"""

import pytest

from bibliofabric.opencitations import OpenCitationsClient


@pytest.fixture
async def client(settings):
    async with OpenCitationsClient(settings=settings) as opencitations_client:
        yield opencitations_client
