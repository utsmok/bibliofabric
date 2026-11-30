"""Zenodo facts about the OAI-PMH harvester: endpoint and error status."""

from bibliofabric.zenodo import ZenodoClient

from ..conftest import BASE_URL


async def test_oai_points_at_the_repository_origin(settings):
    """The endpoint is the origin of the base URL plus ``/oai2d``."""
    assert BASE_URL == "https://zenodo.org/api"
    async with ZenodoClient(settings=settings) as zenodo_client:
        harvester = zenodo_client.oai
    assert harvester._endpoint == "https://zenodo.org/oai2d"


async def test_oai_endpoint_follows_a_base_url_override(settings):
    async with ZenodoClient(
        settings=settings, base_url="https://example.org/api"
    ) as zenodo_client:
        assert zenodo_client.oai._endpoint == "https://example.org/oai2d"


async def test_oai_answers_oai_errors_with_http_422(settings):
    async with ZenodoClient(settings=settings) as zenodo_client:
        assert zenodo_client.oai._error_status == 422
