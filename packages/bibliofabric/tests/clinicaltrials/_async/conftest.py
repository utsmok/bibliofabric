"""Variant-specific client fixtures.

The generator renames ``ClinicalTrialsClient`` to ``ClinicalTrialsSyncClient``
in the generated ``tests/_sync`` twin, so each variant builds its own client
here.
"""

import pytest

from bibliofabric.clinicaltrials import ClinicalTrialsClient


@pytest.fixture
async def client(settings):
    async with ClinicalTrialsClient(settings=settings) as clinicaltrials_client:
        yield clinicaltrials_client
