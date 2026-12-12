"""The async client used by the ``_async`` tests; the ``_sync`` twin is generated."""

import pytest

from bibliofabric.opentextbooklibrary import OpenTextbookLibraryClient


@pytest.fixture
async def client(settings):
    """An async client over the production base URL, no pacing."""
    async with OpenTextbookLibraryClient(settings=settings) as client:
        yield client
