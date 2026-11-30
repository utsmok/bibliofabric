"""The optional personal token: the ``Authorization: token`` header."""

from bibliofabric.figshare import FigshareClient, FigshareSettings

from ..conftest import ARTICLE_ID, load_fixture

ARTICLE_PAYLOAD = load_fixture("article")

TOKEN_SETTINGS = FigshareSettings(
    _env_file=None,
    api_token="secret-value",
    mailto=None,
    user_agent=None,
    max_requests_per_second=1_000_000.0,
    max_concurrency=5,
    max_retries=0,
    max_retry_wait=0.05,
    timeout=5.0,
)
NO_TOKEN_SETTINGS = FigshareSettings(
    _env_file=None,
    api_token=None,
    mailto=None,
    user_agent=None,
    max_requests_per_second=1_000_000.0,
    max_concurrency=5,
    max_retries=0,
    max_retry_wait=0.05,
    timeout=5.0,
)


async def test_token_is_sent_as_a_token_header(httpx_mock):
    httpx_mock.add_response(json=ARTICLE_PAYLOAD)
    async with FigshareClient(settings=TOKEN_SETTINGS) as client:
        await client.articles.get(ARTICLE_ID)
    request = httpx_mock.get_requests()[-1]
    assert request.headers["Authorization"] == "token secret-value"


async def test_no_token_sends_no_authorization_header(settings, httpx_mock):
    httpx_mock.add_response(json=ARTICLE_PAYLOAD)
    async with FigshareClient(settings=settings) as client:
        await client.articles.get(ARTICLE_ID)
    request = httpx_mock.get_requests()[-1]
    assert "Authorization" not in request.headers


async def test_api_token_kwarg_overrides_settings(httpx_mock):
    httpx_mock.add_response(json=ARTICLE_PAYLOAD)
    async with FigshareClient(settings=NO_TOKEN_SETTINGS, api_token="kwarg") as client:
        await client.articles.get(ARTICLE_ID)
    request = httpx_mock.get_requests()[-1]
    assert request.headers["Authorization"] == "token kwarg"


async def test_empty_api_token_kwarg_forces_anonymous_access(httpx_mock):
    httpx_mock.add_response(json=ARTICLE_PAYLOAD)
    async with FigshareClient(settings=TOKEN_SETTINGS, api_token="") as client:
        await client.articles.get(ARTICLE_ID)
    request = httpx_mock.get_requests()[-1]
    assert "Authorization" not in request.headers
