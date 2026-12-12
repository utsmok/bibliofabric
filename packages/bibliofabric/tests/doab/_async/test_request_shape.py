"""Outgoing request shape: paths, params, paging, guards, the REST gate."""

import httpx
import pytest

from bibliofabric import AuthError, ConfigurationError
from bibliofabric.doab import DoabClient, DoabSettings, collection, normalize_handle

from ..conftest import BASE_URL, HANDLE, ITEM_UUID, load_fixture

ITEM = load_fixture("item.json")
SEARCH_PAGE = load_fixture("search_page.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_search_sends_query_expand_and_json_accept(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    await client.works.search(query="open access monographs")
    request = last_request(httpx_mock)
    assert request.method == "GET"
    assert request.url.path == "/rest/search"
    assert last_params(httpx_mock) == {
        "query": "open access monographs",
        "expand": "metadata,bitstreams",
        "limit": "25",
        "offset": "0",
    }
    assert request.headers["accept"] == "application/json"


async def test_search_supports_filters_sort_and_paging(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    await client.works.search(
        query=collection("Knowledge Unlatched (KU)"),
        sort="dc.date.accessioned_dt:desc",
        page=3,
        page_size=10,
    )
    assert last_params(httpx_mock) == {
        "query": 'oapen.collection:"Knowledge Unlatched (KU)"',
        "expand": "metadata,bitstreams",
        "sort": "dc.date.accessioned_dt|desc",
        "limit": "10",
        "offset": "20",
    }


async def test_apikey_travels_as_query_parameter(httpx_mock):
    settings = DoabSettings(
        _env_file=None,
        apikey="secret-key",
        mailto=None,
        user_agent=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
    httpx_mock.add_response(json=SEARCH_PAGE)
    async with DoabClient(settings=settings) as keyed_client:
        await keyed_client.works.search(query="water")
    assert last_params(httpx_mock)["apikey"] == "secret-key"


async def test_empty_apikey_string_forces_keyless_access(httpx_mock):
    settings = DoabSettings(
        _env_file=None,
        apikey="secret-key",
        mailto=None,
        user_agent=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
    httpx_mock.add_response(json=SEARCH_PAGE)
    async with DoabClient(settings=settings, apikey="") as keyed_client:
        await keyed_client.works.search(query="water")
    assert "apikey" not in last_params(httpx_mock)


async def test_get_sends_uuid_to_items_route(client, httpx_mock):
    httpx_mock.add_response(json=ITEM)
    got = await client.works.get(ITEM_UUID)
    assert got.uuid == ITEM_UUID
    assert last_request(httpx_mock).url.path == f"/rest/items/{ITEM_UUID}"


async def test_by_handle_accepts_every_spelling(client, httpx_mock):
    for value in (
        HANDLE,
        f"https://directory.doabooks.org/handle/{HANDLE}",
        f"https://hdl.handle.net/{HANDLE}",
        f"oai:directory.doabooks.org:{HANDLE}",
    ):
        httpx_mock.add_response(json=ITEM)
        got = await client.works.by_handle(value)
        assert got.handle == HANDLE
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == [f"/rest/handle/{HANDLE}"] * 4


async def test_by_handle_rejects_other_handles(client):
    with pytest.raises(ConfigurationError, match="not a DOAB handle"):
        await client.works.by_handle("oai:directory.doabooks.org:12.345/678")


async def test_count_is_unsupported(client):
    with pytest.raises(ConfigurationError, match="does not support count"):
        await client.works.count()


async def test_address_gate_raises_api_error(client, httpx_mock):
    httpx_mock.add_response(
        status_code=403, text="Your address is not allowed to access this API"
    )
    with pytest.raises(AuthError, match="not allowed"):
        await client.works.search(query="water")


def test_normalize_handle_accepts_bare_handle():
    assert normalize_handle(HANDLE) == HANDLE
    assert normalize_handle(f"oai:directory.doabooks.org:{HANDLE}") == HANDLE


def test_dialect_constants_point_at_doab():
    assert BASE_URL == "https://directory.doabooks.org/rest"
    assert isinstance(httpx.URL(BASE_URL).host, str)
