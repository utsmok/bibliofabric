"""Outgoing request shape: filters, detail route, unsupported ops."""

import pytest

from bibliofabric.exceptions import ConfigurationError, NotFoundError
from bibliofabric.re3data import Re3dataFilters

from ..conftest import DETAIL_XML, LIST_XML


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> list[tuple[str, str]]:
    return list(last_request(httpx_mock).url.params.multi_items())


def last_path(httpx_mock) -> str:
    return last_request(httpx_mock).url.raw_path.decode().split("?", 1)[0]


async def test_search_sends_the_query_parameter(client, httpx_mock):
    httpx_mock.add_response(content=LIST_XML.encode())
    await client.repositories.search(query="WDCC")
    assert last_path(httpx_mock).endswith("/repositories")
    assert ("query", "WDCC") in last_params(httpx_mock)


async def test_search_repeats_array_filter_values(client, httpx_mock):
    httpx_mock.add_response(content=LIST_XML.encode())
    filters = Re3dataFilters(countries=["NZL", "DEU"], types="institutional")
    await client.repositories.search(filters=filters)
    params = last_params(httpx_mock)
    assert ("countries[]", "NZL") in params
    assert ("countries[]", "DEU") in params
    assert ("types[]", "institutional") in params


async def test_search_accepts_raw_mapping_filters(client, httpx_mock):
    httpx_mock.add_response(content=LIST_XML.encode())
    await client.repositories.search(filters={"subjects[]": "11204"})
    assert ("subjects[]", "11204") in last_params(httpx_mock)


async def test_search_forwards_raw_params(client, httpx_mock):
    httpx_mock.add_response(content=LIST_XML.encode())
    await client.repositories.search(
        filters=Re3dataFilters(types="institutional"),
        params={"pidSystems[]": "DOI"},
    )
    params = last_params(httpx_mock)
    assert ("types[]", "institutional") in params
    assert ("pidSystems[]", "DOI") in params


async def test_search_without_a_filter_sends_unfiltered_request(client, httpx_mock):
    httpx_mock.add_response(content=LIST_XML.encode())
    page = await client.repositories.search()
    assert last_request(httpx_mock).method == "GET"
    assert last_path(httpx_mock).endswith("/repositories")
    assert last_params(httpx_mock) == []
    assert len(page.results) == 2
    assert page.total is None
    assert page.next_cursor is None
    assert [summary.id for summary in page.results] == [
        "r3d100010299",
        "r3d100014169",
    ]


async def test_iterate_collect_and_first_work_without_filters(client, httpx_mock):
    httpx_mock.add_response(content=LIST_XML.encode())
    iterated = [summary.id async for summary in client.repositories.iterate()]
    assert iterated == ["r3d100010299", "r3d100014169"]
    assert last_params(httpx_mock) == []

    httpx_mock.add_response(content=LIST_XML.encode())
    collected = await client.repositories.collect()
    assert [summary.id for summary in collected] == ["r3d100010299", "r3d100014169"]
    assert last_params(httpx_mock) == []

    httpx_mock.add_response(content=LIST_XML.encode())
    first = await client.repositories.first()
    assert first is not None
    assert first.id == "r3d100010299"
    assert last_params(httpx_mock) == []


async def test_search_returns_summaries_without_a_total(client, httpx_mock):
    httpx_mock.add_response(content=LIST_XML.encode())
    page = await client.repositories.search(query="WDCC")
    assert len(page.results) == 2
    assert page.total is None
    assert page.next_cursor is None
    assert page.results[0].id == "r3d100010299"


async def test_iterate_yields_every_summary_once(client, httpx_mock):
    httpx_mock.add_response(content=LIST_XML.encode())
    collected = [
        summary.id async for summary in client.repositories.iterate(query="WDCC")
    ]
    assert collected == ["r3d100010299", "r3d100014169"]


async def test_first_returns_the_first_summary(client, httpx_mock):
    httpx_mock.add_response(content=LIST_XML.encode())
    first = await client.repositories.first(query="WDCC")
    assert first.id == "r3d100010299"
    assert ("query", "WDCC") in last_params(httpx_mock)


async def test_get_builds_the_detail_path(client, httpx_mock):
    httpx_mock.add_response(content=DETAIL_XML.encode())
    repository = await client.repository.get("r3d100010468")
    assert last_path(httpx_mock).endswith("/repository/r3d100010468")
    assert repository.re3data_id == "r3d100010468"
    assert repository.name == "Zenodo"


async def test_get_unknown_id_raises_not_found(client, httpx_mock):
    body = (
        b'<?xml version="1.0"?>\n<response><status>404</status>'
        b"<detail>Not Found</detail></response>"
    )
    httpx_mock.add_response(status_code=404, content=body)
    with pytest.raises(NotFoundError):
        await client.repository.get("r3d999999999")


async def test_get_requires_an_id(client):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.repository.get("   ")


async def test_get_rejects_select(client):
    with pytest.raises(ConfigurationError, match="field selection"):
        await client.repository.get("r3d100010468", select=["name"])


async def test_list_resource_has_no_single_record_route(client):
    with pytest.raises(ConfigurationError, match="does not support"):
        await client.repositories.get("r3d100010468")


async def test_list_resource_has_no_count(client):
    with pytest.raises(ConfigurationError, match="does not support"):
        await client.repositories.count(query="WDCC")


async def test_detail_resource_has_no_search(client):
    with pytest.raises(ConfigurationError, match="does not support"):
        await client.repository.search(query="WDCC")
