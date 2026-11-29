"""Async client fixture; the generator renames the class in tests/_sync/."""

import pytest

from bibliofabric.wikidata import WikidataClient


@pytest.fixture
async def client(settings):
    async with WikidataClient(settings=settings) as wikidata_client:
        yield wikidata_client
