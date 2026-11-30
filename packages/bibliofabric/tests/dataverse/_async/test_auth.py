"""The optional API key: the ``X-Dataverse-key`` header and overrides."""

from bibliofabric.dataverse import DataverseClient, DataverseSettings

from ..conftest import DATASET_ID, dataset

KEY_SETTINGS = DataverseSettings(
    _env_file=None,
    api_key="secret-key",
    base_url="https://dataverse.harvard.edu/api/v1/",
    mailto=None,
    user_agent=None,
    max_requests_per_second=1_000_000.0,
    max_concurrency=5,
    max_retries=0,
    max_retry_wait=0.05,
    timeout=5.0,
)
NO_KEY_SETTINGS = DataverseSettings(
    _env_file=None,
    api_key=None,
    base_url="https://dataverse.harvard.edu/api/v1/",
    mailto=None,
    user_agent=None,
    max_requests_per_second=1_000_000.0,
    max_concurrency=5,
    max_retry_wait=0.05,
    max_retries=0,
    timeout=5.0,
)


async def test_api_key_is_sent_as_the_dataverse_key_header(httpx_mock):
    httpx_mock.add_response(json=dataset())
    async with DataverseClient(settings=KEY_SETTINGS) as client:
        await client.datasets.get(DATASET_ID)
    request = httpx_mock.get_requests()[-1]
    assert request.headers["X-Dataverse-key"] == "secret-key"


async def test_no_key_sends_no_key_header(settings, httpx_mock):
    httpx_mock.add_response(json=dataset())
    async with DataverseClient(settings=settings) as client:
        await client.datasets.get(DATASET_ID)
    request = httpx_mock.get_requests()[-1]
    assert "X-Dataverse-key" not in request.headers


async def test_api_key_kwarg_overrides_settings(httpx_mock):
    httpx_mock.add_response(json=dataset())
    async with DataverseClient(settings=NO_KEY_SETTINGS, api_key="kwarg-key") as client:
        await client.datasets.get(DATASET_ID)
    request = httpx_mock.get_requests()[-1]
    assert request.headers["X-Dataverse-key"] == "kwarg-key"


async def test_empty_api_key_kwarg_forces_anonymous_access(httpx_mock):
    httpx_mock.add_response(json=dataset())
    async with DataverseClient(settings=KEY_SETTINGS, api_key="") as client:
        await client.datasets.get(DATASET_ID)
    request = httpx_mock.get_requests()[-1]
    assert "X-Dataverse-key" not in request.headers


async def test_base_url_kwarg_overrides_the_settings_base(settings, httpx_mock):
    httpx_mock.add_response(json=dataset())
    async with DataverseClient(
        settings=settings, base_url="https://demo.dataverse.org/api/v1/"
    ) as client:
        await client.datasets.get(DATASET_ID)
    request = httpx_mock.get_requests()[-1]
    assert request.url.host == "demo.dataverse.org"
