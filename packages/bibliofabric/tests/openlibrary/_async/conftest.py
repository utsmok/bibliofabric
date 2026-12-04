"""Variant-specific client fixtures.

The generator renames ``OpenLibraryClient`` to ``OpenLibrarySyncClient`` in
the generated ``tests/_sync`` twin, so each variant builds its own client
here.
"""

import pytest

from bibliofabric.openlibrary import OpenLibraryClient


@pytest.fixture
async def client(settings):
    async with OpenLibraryClient(settings=settings) as openlibrary_client:
        yield openlibrary_client
