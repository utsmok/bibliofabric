"""Variant-specific client fixtures.

The generator renames ``SemanticScholarClient`` to
``SemanticScholarSyncClient`` in the generated ``tests/_sync`` twin, so
each variant builds its own client here.
"""

import pytest

from bibliofabric.semanticscholar import SemanticScholarClient


@pytest.fixture
async def client(settings):
    async with SemanticScholarClient(settings=settings) as s2_client:
        yield s2_client
