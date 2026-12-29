"""Variant-specific client fixtures.

The generator renames ``InternetArchiveScholarClient`` to
``InternetArchiveScholarSyncClient`` in the generated ``tests/_sync`` twin,
so each variant builds its own client here.
"""

import pytest

from bibliofabric.internetarchivescholar import InternetArchiveScholarClient

from ..conftest import BASE_URL


@pytest.fixture
async def client(settings):
    async with InternetArchiveScholarClient(
        settings=settings, base_url=BASE_URL
    ) as scholar_client:
        yield scholar_client
