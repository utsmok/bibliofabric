"""Outgoing request shape of the v2 surface: paths, params, paging, guards."""

import pytest

from bibliofabric.exceptions import ConfigurationError, NotFoundError
from bibliofabric.jufo import V2SearchFilters

from ..conftest import BASE_URL, load_fixture

SERIES = load_fixture("v2_channel_series.json")
HITS_NAME = load_fixture("v2_hits_name.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_get_uses_the_v2_channel_path(client, httpx_mock):
    httpx_mock.add_response(json=[SERIES])
    await client.v2.channels.get(89817)
    assert last_request(httpx_mock).url.path == "/v2.0/channel/89817"
    assert last_request(httpx_mock).headers["accept"] == "application/json"


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("89817", "89817"),
        (89817, "89817"),
        ("https://jufo-rest.csc.fi/v2.0/channel/89817", "89817"),
        (f"{BASE_URL}/kanava/89817", "89817"),
    ],
)
async def test_get_accepts_id_forms(client, httpx_mock, given, expected):
    """The digits, the int, and the record URL forms address one channel."""
    httpx_mock.add_response(json=[SERIES])
    await client.v2.channels.get(given)
    assert last_request(httpx_mock).url.path == f"/v2.0/channel/{expected}"


async def test_get_rejects_a_non_numeric_id(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="not a JUFO id"):
        await client.v2.channels.get("naturen")
    assert not httpx_mock.get_requests()


async def test_get_raises_not_found_on_404(client, httpx_mock):
    """A missing id answers 404 with an empty body."""
    httpx_mock.add_response(status_code=404)
    with pytest.raises(NotFoundError):
        await client.v2.channels.get("999999999")


async def test_exists_reads_the_body_with_get(client, httpx_mock):
    """HEAD behavior is undocumented upstream, so exists() uses GET."""
    httpx_mock.add_response(status_code=404)
    httpx_mock.add_response(json=[SERIES])
    assert await client.v2.channels.exists("999999999") is False
    assert await client.v2.channels.exists(89817) is True
    assert [r.method for r in httpx_mock.get_requests()] == ["GET", "GET"]


async def test_search_sends_default_size_and_name_param(client, httpx_mock):
    httpx_mock.add_response(json=HITS_NAME)
    await client.v2.searches.search(query="nature")
    assert last_request(httpx_mock).url.path == "/v2.0/search"
    assert last_params(httpx_mock) == {"name": "nature", "_size": "10", "_from": "0"}


async def test_search_filter_model_serializes_aliases(client, httpx_mock):
    httpx_mock.add_response(json=[])
    await client.v2.searches.search(
        V2SearchFilters(
            name="nature",
            channel_type="series",
            min_modified="2020-01-01",
        )
    )
    assert last_params(httpx_mock) == {
        "name": "nature",
        "type": "series",
        "min_modified": "2020-01-01",
        "_size": "10",
        "_from": "0",
    }


async def test_search_accepts_a_mapping_and_both_name_params(client, httpx_mock):
    httpx_mock.add_response(json=[])
    await client.v2.searches.search({"title": "computer", "issn": "0028-0887"})
    assert last_params(httpx_mock) == {
        "title": "computer",
        "issn": "0028-0887",
        "_size": "10",
        "_from": "0",
    }


async def test_search_without_criteria_pages_the_database(client, httpx_mock):
    """Match-all is a legitimate paged walk on v2, unlike v1.1."""
    httpx_mock.add_response(json=[])
    await client.v2.searches.search()
    assert last_params(httpx_mock) == {"_size": "10", "_from": "0"}


async def test_page_maps_to_a_zero_based_offset(client, httpx_mock):
    httpx_mock.add_response(json=[])
    await client.v2.searches.search(query="nature", page=3, page_size=25)
    assert last_params(httpx_mock) == {
        "name": "nature",
        "_size": "25",
        "_from": "50",
    }


async def test_page_size_clamps_at_the_server_cap(client, httpx_mock):
    """The server answers _size=500 with 100 records; the client clamps first."""
    httpx_mock.add_response(json=[])
    await client.v2.searches.search(query="nature", page_size=500)
    assert last_params(httpx_mock) == {"name": "nature", "_size": "100", "_from": "0"}


async def test_iterate_walks_offset_pages_until_an_empty_page(client, httpx_mock):
    httpx_mock.add_response(json=HITS_NAME[:2])
    httpx_mock.add_response(json=HITS_NAME[:1])
    httpx_mock.add_response(json=[])
    records = [record async for record in client.v2.searches.iterate(page_size=2)]
    assert len(records) == 3
    assert [r.url.params["_from"] for r in httpx_mock.get_requests()] == ["0", "2", "4"]
    assert all(r.url.params["_size"] == "2" for r in httpx_mock.get_requests())


async def test_identifier_lookups_send_their_params(client, httpx_mock):
    httpx_mock.add_response(json=[])
    await client.v2.searches.by_issn("1504-3118")
    assert last_params(httpx_mock) == {
        "issn": "1504-3118",
        "_size": "10",
        "_from": "0",
    }
    httpx_mock.add_response(json=[])
    await client.v2.searches.by_isbn_prefix("978-3-540")
    assert last_params(httpx_mock) == {"isbn": "978-3-540", "_size": "10", "_from": "0"}
    httpx_mock.add_response(json=[])
    await client.v2.searches.by_abbreviation("GRAPP")
    assert last_params(httpx_mock) == {"abbr": "GRAPP", "_size": "10", "_from": "0"}


async def test_unsupported_options_raise_without_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="sorting"):
        await client.v2.searches.search(query="nature", sort="level")
    with pytest.raises(ConfigurationError, match="field selection"):
        await client.v2.searches.search(query="nature", select=["title"])
    with pytest.raises(ConfigurationError, match="count"):
        await client.v2.searches.count(query="nature")
    with pytest.raises(ConfigurationError, match="client.v2.channels.get"):
        await client.v2.searches.get("89817")
    with pytest.raises(ConfigurationError, match="disabled"):
        await client.v2.searches.batch_get(["89817"])
    assert not httpx_mock.get_requests()


async def test_guards_raise_before_a_request(client, httpx_mock):
    """Bad filter values would cost an empty-bodied HTTP 500 upstream."""
    with pytest.raises(ConfigurationError, match="unknown search criteria"):
        await client.v2.searches.search({"nimi": "nature"})
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.v2.searches.search(query="   ")
    with pytest.raises(ConfigurationError, match="not a usable ISSN"):
        await client.v2.searches.search({"issn": "1504-3119"})
    with pytest.raises(ConfigurationError, match="not a usable ISBN prefix"):
        await client.v2.searches.search({"isbn": "9783540"})
    with pytest.raises(ConfigurationError, match="valid JUFO v2 channel type"):
        await client.v2.searches.search({"type": "qwerty"})
    with pytest.raises(ConfigurationError, match="YYYY-MM-DD"):
        await client.v2.searches.search({"min_modified": "banana"})
    assert not httpx_mock.get_requests()
