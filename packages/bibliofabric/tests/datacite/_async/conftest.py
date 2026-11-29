"""Variant-specific client fixtures.

The generator renames ``DataCiteClient`` to ``DataCiteSyncClient`` in
the generated ``tests/_sync`` twin, so each variant builds its own client
here.
"""

import pytest

from bibliofabric.datacite import DataCiteClient


@pytest.fixture
async def client(settings):
    async with DataCiteClient(settings=settings) as datacite_client:
        yield datacite_client
