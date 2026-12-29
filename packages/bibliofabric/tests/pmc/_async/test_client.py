"""The client: two hosts, contact parameters, and the resource attributes."""

from bibliofabric.pmc import (
    ArticlesResource,
    OpenDataResource,
    PmcClient,
    PmcSettings,
)

from ..conftest import EMAIL, IDCONV_ROUTE, load_fixture

DOI_WARNINGS = load_fixture("idconv_doi_warnings.json")


def test_base_urls_can_be_overridden(settings):
    client = PmcClient(
        settings=settings,
        base_url="http://idconv.test/api",
        opendata_base_url="http://bucket.test",
    )
    assert client.base_url == "http://idconv.test/api"
    assert client.opendata_base_url == "http://bucket.test"


async def test_client_reads_two_hosts_and_keeps_its_resources(settings):
    async with PmcClient(settings=settings) as client:
        assert (
            client.base_url
            == "https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles"
        )
        assert client.opendata_base_url == "https://pmc-oa-opendata.s3.amazonaws.com"
        assert isinstance(client.articles, ArticlesResource)
        assert isinstance(client.opendata, OpenDataResource)
        assert client.articles is client.articles
        assert client.opendata is client.opendata


def test_mailto_serves_as_the_email_when_no_email_is_set():
    settings = PmcSettings(
        _env_file=None,
        email=None,
        mailto="contact@example.org",
        tool="bibliofabric",
        max_requests_per_second=None,
    )
    assert settings.email is None
    assert "contact@example.org" in settings.effective_user_agent()


async def test_request_sends_tool_and_email(client, httpx_mock):
    httpx_mock.add_response(json=DOI_WARNINGS, url=IDCONV_ROUTE, is_reusable=True)
    await client.articles.get("PMC7611378")
    params = dict(httpx_mock.get_requests()[-1].url.params)
    assert params["tool"] == "bibliofabric"
    assert params["email"] == EMAIL


async def test_request_without_an_email_sends_none(httpx_mock):
    """The converter then warns in the envelope instead of refusing."""
    settings = PmcSettings(
        _env_file=None,
        email=None,
        mailto=None,
        tool="bibliofabric",
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
    httpx_mock.add_response(json=DOI_WARNINGS, url=IDCONV_ROUTE, is_reusable=True)
    async with PmcClient(settings=settings) as anonymous:
        await anonymous.articles.get("PMC7611378")
        assert anonymous.articles.last_warnings == (
            "query param `email` is missing.",
            "query param `tool` is missing.",
        )
    params = dict(httpx_mock.get_requests()[-1].url.params)
    assert "email" not in params
    assert params["tool"] == "bibliofabric"


async def test_tool_and_email_arguments_override_the_settings(settings, httpx_mock):
    httpx_mock.add_response(json=DOI_WARNINGS, url=IDCONV_ROUTE)
    async with PmcClient(
        settings=settings, tool="my-tool", email="me@example.org"
    ) as client:
        await client.articles.get("PMC7611378")
    params = dict(httpx_mock.get_requests()[-1].url.params)
    assert params["tool"] == "my-tool"
    assert params["email"] == "me@example.org"
