"""The client: settings, default headers, and the shapes errors take."""

import httpx
import pytest

from bibliofabric import APIError, BlockedError, ConfigurationError, NotFoundError
from bibliofabric.dspace import DspaceClient, DspaceSettings

from ..conftest import API, BASE_URL, load_json

NOT_FOUND = load_json("not_found.json")
ITEM = load_json("item.json")
UUID = ITEM["uuid"]


def test_client_requires_an_installation(monkeypatch):
    monkeypatch.delenv("DSPACE_BASE_URL", raising=False)
    settings = DspaceSettings(_env_file=None)
    assert settings.base_url is None
    with pytest.raises(ConfigurationError, match="DSPACE_BASE_URL"):
        DspaceClient(settings=settings)


@pytest.mark.parametrize(
    "value",
    [
        "https://dspace.mit.edu",
        "https://dspace.mit.edu/",
        "https://dspace.mit.edu/server/api",
        "https://dspace.mit.edu/server/api/",
        " https://dspace.mit.edu ",
    ],
)
def test_settings_keep_the_installation_root(value):
    assert DspaceSettings(_env_file=None, base_url=value).base_url == (
        "https://dspace.mit.edu"
    )


async def test_client_talks_to_the_rest_api_under_the_installation(client):
    assert client.base_url == API
    assert client.installation_url == BASE_URL


async def test_client_overrides_the_installation(settings):
    async with DspaceClient(settings=settings, base_url="https://other.test") as other:
        assert other.base_url == "https://other.test/server/api"


async def test_every_request_asks_for_json(client, httpx_mock):
    httpx_mock.add_response(json=ITEM, url=f"{API}/core/items/{UUID}")
    item = await client.items.get(UUID)
    assert item.uuid == UUID
    request = httpx_mock.get_requests()[-1]
    assert request.headers["accept"] == "application/json"


async def test_a_404_body_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(json=NOT_FOUND, status_code=404, url=f"{API}/core/items/x")
    with pytest.raises(NotFoundError):
        await client.items.get("x")


async def test_a_waf_page_raises_api_error(client, httpx_mock):
    """AWS WAF answers a CAPTCHA page with 405 text/html; it is not a payload."""
    httpx_mock.add_response(
        text="<!DOCTYPE html><html><head><title>Human Verification</title></head></html>",
        status_code=405,
        headers={"content-type": "text/html; charset=UTF-8"},
        url=f"{API}/core/items/{UUID}",
    )
    with pytest.raises(APIError) as info:
        await client.items.get(UUID)
    assert info.value.response is not None
    assert info.value.response.status_code == 405


async def test_an_aws_waf_405_header_raises_blocked_error(client, httpx_mock):
    """AWS WAF 405 with x-amzn-waf-action raises BlockedError."""
    httpx_mock.add_response(
        text="<!DOCTYPE html><html><head><title>Human Verification</title></head></html>",
        status_code=405,
        headers={
            "content-type": "text/html; charset=UTF-8",
            "x-amzn-waf-action": "captcha",
        },
        url=f"{API}/core/items/{UUID}",
    )
    with pytest.raises(BlockedError) as info:
        await client.items.get(UUID)
    assert info.value.response is not None
    assert info.value.response.status_code == 405


async def test_an_aws_waf_405_html_challenge_raises_blocked_error(client, httpx_mock):
    """AWS WAF 405 with challenge script markers raises BlockedError."""
    httpx_mock.add_response(
        text=(
            "<!DOCTYPE html><html><head><title>Human Verification</title>"
            "<script>window.awsWafCookieDomainList=[];window.gokuProps={};</script>"
            "</head></html>"
        ),
        status_code=405,
        headers={"content-type": "text/html; charset=UTF-8"},
        url=f"{API}/core/items/{UUID}",
    )
    with pytest.raises(BlockedError) as info:
        await client.items.get(UUID)
    assert info.value.response is not None
    assert info.value.response.status_code == 405


async def test_a_body_that_is_no_item_raises_validation_error(client, httpx_mock):
    httpx_mock.add_response(json=["not", "an", "item"], url=f"{API}/core/items/{UUID}")
    with pytest.raises(Exception, match="DspaceItem"):
        await client.items.get(UUID)


async def test_a_caller_owned_http_client_is_kept_open(settings):
    owned = httpx.AsyncClient()
    async with DspaceClient(settings=settings, http_client=owned) as client:
        await client.aclose()
    assert not owned.is_closed
    await owned.aclose()
