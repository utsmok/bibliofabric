"""Variant-specific client fixtures.

The generator renames ``IdentifiersDotOrgClient`` to
``IdentifiersDotOrgSyncClient`` in the generated ``tests/_sync`` twin, so
each variant builds its own client here.
"""

import pytest

from bibliofabric.identifiersdotorg import IdentifiersDotOrgClient


@pytest.fixture
async def client(settings):
    async with IdentifiersDotOrgClient(settings=settings) as idorg_client:
        yield idorg_client
