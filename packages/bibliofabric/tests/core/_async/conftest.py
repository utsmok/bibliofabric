"""Async client fixtures for the CORE tests.

The generator renames ``CoreClient`` to ``CoreSyncClient`` in the generated
``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.core import CoreClient


@pytest.fixture
async def client(settings):
    async with CoreClient(settings=settings) as core_client:
        yield core_client


@pytest.fixture
async def keyless_client(keyless_settings):
    async with CoreClient(settings=keyless_settings) as core_client:
        yield core_client
