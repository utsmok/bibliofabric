"""Variant-specific client fixtures.

The generator renames ``NihReporterClient`` to ``NihReporterSyncClient`` in
the generated ``tests/_sync`` twin, so each variant builds its own client
here.
"""

import pytest

from bibliofabric.nihreporter import NihReporterClient


@pytest.fixture
async def client(settings):
    async with NihReporterClient(settings=settings) as nihreporter_client:
        yield nihreporter_client
