"""Constructor behavior of ``OsfPreprintsClient``: headers, auth, base URL."""

import pytest
from pydantic import BaseModel

import bibliofabric.osfpreprints as osf_pkg
from bibliofabric.osfpreprints import OsfPreprintsClient, OsfPreprintsSettings

from ..conftest import load_fixture


def settings(**overrides) -> OsfPreprintsSettings:
    """Deterministic settings with ``user_agent`` unpinned."""
    fields: dict = {
        "api_key": None,
        "timeout": 5.0,
        "connect_timeout": None,
        "follow_redirects": False,
        "max_retries": 0,
        "max_retry_wait": 0.05,
        "max_requests_per_second": 1_000_000.0,
        "max_concurrency": 5,
        "rate_limits": {},
        "user_agent": None,
        "mailto": None,
    }
    fields.update(overrides)
    return OsfPreprintsSettings(_env_file=None, **fields)


async def test_sends_the_jsonapi_accept_header(httpx_mock, settings):
    httpx_mock.add_response(json={"data": []})
    async with OsfPreprintsClient(settings=settings) as client:
        await client.preprints.search()
    request = httpx_mock.get_requests()[0]
    assert request.headers["Accept"] == "application/vnd.api+json"


async def test_anonymous_by_default(httpx_mock, settings):
    httpx_mock.add_response(json={"data": []})
    async with OsfPreprintsClient(settings=settings) as client:
        await client.preprints.search()
    assert "authorization" not in httpx_mock.get_requests()[0].headers


async def test_api_key_travels_as_bearer(httpx_mock):
    httpx_mock.add_response(json={"data": []})
    client_settings = settings(api_key="tok123")
    async with OsfPreprintsClient(settings=client_settings) as client:
        await client.preprints.search()
    assert httpx_mock.get_requests()[0].headers["Authorization"] == "Bearer tok123"


async def test_api_key_argument_overrides_settings(httpx_mock):
    httpx_mock.add_response(json={"data": []})
    async with OsfPreprintsClient(
        settings=settings(api_key="settings-token"), api_key="argument-token"
    ) as client:
        await client.preprints.search()
    request = httpx_mock.get_requests()[0]
    assert request.headers["Authorization"] == "Bearer argument-token"


async def test_blank_api_key_forces_anonymous(httpx_mock):
    httpx_mock.add_response(json={"data": []})
    async with OsfPreprintsClient(settings=settings(api_key=" "), api_key="") as client:
        await client.preprints.search()
    assert "authorization" not in httpx_mock.get_requests()[0].headers


async def test_base_url_override(httpx_mock):
    httpx_mock.add_response(json={"data": []})
    async with OsfPreprintsClient(
        settings=settings(), base_url="https://api.test.osf.io/v2"
    ) as client:
        await client.preprints.search()
    assert httpx_mock.get_requests()[0].url.host == "api.test.osf.io"


@pytest.mark.parametrize(
    ("path_call", "expected_path", "fixture"),
    [
        pytest.param(
            lambda c: c.preprints.get("muryv_v2"),
            "/v2/preprints/muryv_v2/",
            "preprint",
            id="get",
        ),
        pytest.param(
            lambda c: c.preprints.files("muryv_v2"),
            "/v2/preprints/muryv_v2/files/",
            "file_folder",
            id="files",
        ),
        pytest.param(
            lambda c: c.providers.get("osf"),
            "/v2/providers/preprints/osf/",
            "provider",
            id="provider_get",
        ),
    ],
)
async def test_item_paths_keep_the_trailing_slash(
    httpx_mock, settings, path_call, expected_path, fixture
):
    httpx_mock.add_response(json={"data": load_fixture(fixture)})
    async with OsfPreprintsClient(settings=settings) as client:
        await path_call(client)
    assert httpx_mock.get_requests()[0].url.path == expected_path


def test_public_osf_resource_export_is_the_envelope_model():
    """The public ``OsfResource`` is the JSON:API model, not the base class."""
    assert issubclass(osf_pkg.OsfResource, BaseModel)
    assert osf_pkg.OsfResource.__module__ == "bibliofabric.osfpreprints.models.common"
    assert not hasattr(osf_pkg, "OsfResourceBase")
