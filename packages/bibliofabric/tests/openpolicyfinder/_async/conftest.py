"""Variant-specific client fixtures.

The generator renames ``OpenPolicyFinderClient`` to
``OpenPolicyFinderSyncClient`` in the generated ``tests/_sync`` twin, so
each variant builds its own client here.
"""

import pytest

from bibliofabric.openpolicyfinder import OpenPolicyFinderClient

from ..conftest import KEY


@pytest.fixture
async def client(settings):
    async with OpenPolicyFinderClient(settings=settings, api_key=KEY) as client:
        yield client


@pytest.fixture
async def anonymous(settings):
    async with OpenPolicyFinderClient(settings=settings) as client:
        yield client
