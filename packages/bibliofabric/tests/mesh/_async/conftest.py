"""Variant-specific client fixtures.

The generator renames ``MeshClient`` to ``MeshSyncClient`` in the generated
``tests/_sync`` twin, so each variant builds its own client here.
"""

import pytest

from bibliofabric.mesh import MeshClient


@pytest.fixture
async def client(settings):
    async with MeshClient(settings=settings) as mesh_client:
        yield mesh_client
