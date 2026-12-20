"""Outgoing request shape: query params, paging, records, unsupported ops."""

import pytest

from bibliofabric import __version__
from bibliofabric.dblp import DblpClient
from bibliofabric.exceptions import ConfigurationError, NotFoundError, ValidationError

from ..conftest import RECORD_XML, author_hit, envelope, publ_hit, venue_hit

PAGE = envelope([publ_hit()])
AUTHORS = envelope([author_hit()])
VENUES = envelope([venue_hit()])


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_path(httpx_mock) -> str:
    return last_request(httpx_mock).url.raw_path.decode().split("?", 1)[0]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_search_sends_query_offset_and_json_format(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    await client.publications.search(query="database")
    assert last_path(httpx_mock) == "/v1/search/publ/api"
    params = last_params(httpx_mock)
    assert params["q"] == "database"
    assert params["format"] == "json"
    assert params["f"] == "0"
    assert params["app"].startswith("bibliofabric_")


async def test_search_forwards_offset_and_page_size(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    await client.publications.search(query="database", page_size=10, page=2)
    params = last_params(httpx_mock)
    assert params["h"] == "10"
    assert params["f"] == "20"


async def test_search_clamps_page_size_to_the_live_cap(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    await client.publications.search(query="database", page_size=500)
    assert last_params(httpx_mock)["h"] == "100"


async def test_author_and_venue_routes(client, httpx_mock):
    httpx_mock.add_response(json=AUTHORS)
    await client.authors.search(query="weikum")
    assert last_path(httpx_mock) == "/v1/search/author/api"
    assert last_params(httpx_mock)["q"] == "weikum"
    httpx_mock.add_response(json=VENUES)
    await client.venues.search(query="sigmod")
    assert last_path(httpx_mock) == "/v1/search/venue/api"


async def test_count_reads_total_with_one_hit(client, httpx_mock):
    httpx_mock.add_response(json=envelope([publ_hit()], total=64983))
    assert await client.publications.count(query="database") == 64983
    assert last_params(httpx_mock)["h"] == "1"


async def test_iterate_walks_offsets(client, httpx_mock):
    httpx_mock.add_response(json=envelope([publ_hit("a")], total=3))
    httpx_mock.add_response(json=envelope([publ_hit("b"), publ_hit("c")], total=3))
    records = [
        record async for record in client.publications.iterate(query="db", page_size=1)
    ]
    assert [record.key for record in records] == ["a", "b", "c"]
    offsets = [request.url.params["f"] for request in httpx_mock.get_requests()]
    assert offsets == ["0", "1"]


async def test_page_reports_total_and_meta(client, httpx_mock):
    httpx_mock.add_response(json=envelope([publ_hit()], total=64983))
    page = await client.publications.search(query="database")
    assert page.total == 64983
    assert page.page == 0
    assert page.meta["query"] == "test*"
    assert page.meta["completions"]["c"]["text"] == "test"
    assert page.meta["hits"]["@total"] == "64983"
    assert "hit" not in page.meta["hits"]


async def test_zero_hits_come_back_empty(client, httpx_mock):
    httpx_mock.add_response(json=envelope([], total=0))
    page = await client.authors.search(query="zzzqqxxxqqq")
    assert page.results == []
    assert page.total == 0


async def test_a_single_hit_object_is_read_like_a_list(client, httpx_mock):
    body = envelope([publ_hit()])
    body["result"]["hits"]["hit"] = body["result"]["hits"]["hit"][0]
    httpx_mock.add_response(json=body)
    page = await client.publications.search(query="database")
    assert len(page.results) == 1


async def test_bad_records_are_reported(client, httpx_mock):
    httpx_mock.add_response(json=envelope([{"info": {"year": "not-a-number"}}]))
    failures: list = []
    page = await client.publications.search(
        query="database", on_error="skip", failures=failures
    )
    assert page.results == []
    assert len(failures) == 1


async def test_bad_records_raise_by_default(client, httpx_mock):
    httpx_mock.add_response(json=envelope([{"info": {"year": "not-a-number"}}]))
    with pytest.raises(ValidationError, match="year"):
        await client.publications.search(query="database")


async def test_records_get_builds_the_record_path(client, httpx_mock):
    httpx_mock.add_response(
        content=RECORD_XML.encode(), headers={"content-type": "text/xml"}
    )
    record = await client.records.get("journals/biodb/JoshiMKJIS25")
    assert record.key == "journals/biodb/JoshiMKJIS25"
    assert record.pubtype == "article"
    assert last_path(httpx_mock) == "/v1/rec/journals/biodb/JoshiMKJIS25.xml"


async def test_records_get_accepts_a_record_url(client, httpx_mock):
    httpx_mock.add_response(
        content=RECORD_XML.encode(), headers={"content-type": "text/xml"}
    )
    record = await client.records.get(
        "https://dblp.org/rec/journals/biodb/JoshiMKJIS25.html"
    )
    assert record.key == "journals/biodb/JoshiMKJIS25"


async def test_records_get_unknown_key_raises(client, httpx_mock):
    httpx_mock.add_response(status_code=404, content=b"<html>404</html>")
    with pytest.raises(NotFoundError):
        await client.records.get("journals/nope/NoSuchKey99")


async def test_records_get_requires_a_key(client):
    with pytest.raises(ConfigurationError, match="empty"):
        await client.records.get("   ")


async def test_records_get_rejects_select(client):
    with pytest.raises(ConfigurationError, match="field selection"):
        await client.records.get("conf/sigmod/X24", select=["title"])


async def test_search_resources_have_no_record_route(client):
    with pytest.raises(ConfigurationError, match="does not support"):
        await client.authors.get("w/GerhardWeikum")
    with pytest.raises(ConfigurationError, match="does not support"):
        await client.venues.exists("sigmod")
    with pytest.raises(ConfigurationError, match="does not support"):
        await client.publications.batch_get(["journals/tods/Author01"])


async def test_records_resource_has_no_search(client):
    with pytest.raises(ConfigurationError, match="does not support"):
        await client.records.search(query="database")


async def test_app_param_defaults_overrides_and_can_be_disabled(settings, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    async with DblpClient(settings=settings) as default_client:
        await default_client.publications.search(query="database")
    assert last_params(httpx_mock)["app"] == f"bibliofabric_{__version__}"

    httpx_mock.add_response(json=PAGE)
    async with DblpClient(settings=settings, app="mytool_1.0") as custom_client:
        await custom_client.publications.search(query="database")
    assert last_params(httpx_mock)["app"] == "mytool_1.0"

    httpx_mock.add_response(json=PAGE)
    async with DblpClient(settings=settings, app="") as disabled_client:
        await disabled_client.publications.search(query="database")
    assert "app" not in last_params(httpx_mock)
