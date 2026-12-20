"""Outgoing request shape: paths, params, filters, paging, and guards."""

import json
from datetime import datetime, timedelta, timezone

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.openpolicyfinder import (
    PublicationFilters,
    PublisherPolicyFilters,
    RepositoryFilters,
)
from bibliofabric.openpolicyfinder.filters import filter_param

from ..conftest import JOURNAL_ID, JOURNAL_ISSN, funder, publication, retrieve_page


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def query_of(httpx_mock) -> dict[str, str]:
    params = last_request(httpx_mock).url.params
    return {key: value for key, value in params.multi_items()}


async def test_search_sends_item_type_limit_and_offset(client, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([]))
    await client.funders.search()
    request = last_request(httpx_mock)
    assert request.method == "GET"
    assert request.url.path == "/retrieve"
    assert query_of(httpx_mock) == {
        "item-type": "funder",
        "format": "Json",
        "limit": "100",
        "offset": "0",
    }


async def test_each_resource_sends_its_item_type(client, httpx_mock):
    for resource, item_type in (
        ("funders", "funder"),
        ("funder_groups", "funder_group"),
        ("publishers", "publisher"),
        ("policies", "publisher_policy"),
        ("journals", "publication"),
        ("repositories", "repository"),
    ):
        httpx_mock.add_response(json=retrieve_page([]))
        await getattr(client, resource).search()
        assert query_of(httpx_mock)["item-type"] == item_type


async def test_filters_serialize_into_one_json_parameter(client, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([]))
    await client.repositories.search(
        filters=RepositoryFilters(name_word="cancer", country="ca")
    )
    query = query_of(httpx_mock)
    assert json.loads(query["filter"]) == [
        ["name", "contains word", "cancer"],
        ["country", "equals", "ca"],
    ]
    assert query["item-type"] == "repository"


async def test_date_range_filters_map_to_gte_and_lte(client, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([]))
    await client.policies.search(
        filters=PublisherPolicyFilters(date_modified_gte="2020-07-05T14:15:48Z")
    )
    assert json.loads(query_of(httpx_mock)["filter"]) == [
        ["date_modified", "gte", "2020-07-05T14:15:48Z"]
    ]


async def test_publication_filter_aliases_keep_wire_names(client, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([]))
    await client.journals.search(
        filters=PublicationFilters(acronym="cancer", publication_type="journal")
    )
    criteria = json.loads(query_of(httpx_mock)["filter"])
    assert ["title_acronym", "equals", "cancer"] in criteria
    assert ["type", "equals", "journal"] in criteria


async def test_raw_mapping_filters_pass_through(client, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([]))
    await client.funders.search(filters={"country": "ca"})
    assert json.loads(query_of(httpx_mock)["filter"]) == [["country", "equals", "ca"]]


async def test_sort_becomes_the_order_parameter(client, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([]))
    await client.publishers.search(sort=["name", "-id"])
    assert query_of(httpx_mock)["order"] == "name,-id"


async def test_page_and_page_size_map_to_offset(client, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([]))
    await client.publishers.search(page=3, page_size=10)
    query = query_of(httpx_mock)
    assert query["offset"] == "20"
    assert query["limit"] == "10"


async def test_page_past_the_offset_window_raises_without_a_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="Position paging"):
        await client.funders.search(page=101, page_size=100)
    assert httpx_mock.get_requests() == []


async def test_page_size_is_clamped_to_100(client, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([]))
    await client.funders.search(page_size=1000)
    assert query_of(httpx_mock)["limit"] == "100"


async def test_cursor_paging_sends_search_after_without_offset(client, httpx_mock):
    httpx_mock.add_response(
        json=retrieve_page([], next_search_after='["57", "2025-10-27 11:31:34"]')
    )
    page = await client.funders.search(cursor='["57"]')
    query = query_of(httpx_mock)
    assert query["search_after"] == '["57"]'
    assert "offset" not in query
    assert page.next_cursor == '["57", "2025-10-27 11:31:34"]'


async def test_exhausted_search_after_gives_no_next_cursor(client, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([]))
    page = await client.funders.search(cursor='["57"]')
    assert page.next_cursor is None


async def test_iterate_walks_search_after_tokens(client, httpx_mock):
    first = retrieve_page([funder()], next_search_after='["58"]', totalHits=2)
    httpx_mock.add_response(json=first)
    httpx_mock.add_response(json=retrieve_page([], totalHits=2))
    records = [record async for record in client.funders.iterate()]
    assert len(records) == 1
    query = query_of(httpx_mock)
    assert query["search_after"] == '["58"]'
    assert "offset" not in query


async def test_count_requests_one_row_and_reports_total(client, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([], totalHits=4211))
    total = await client.publishers.count()
    assert total == 4211
    query = query_of(httpx_mock)
    assert query["limit"] == "1"
    assert query["offset"] == "0"


async def test_get_uses_retrieve_by_id_with_item_type(client, httpx_mock):
    httpx_mock.add_response(json={"items": [publication()]})
    record = await client.journals.get(JOURNAL_ID)
    assert record.id == JOURNAL_ID
    request = last_request(httpx_mock)
    assert request.url.path == "/retrieve_by_id"
    query = {key: value for key, value in request.url.params.multi_items()}
    assert query == {"item-type": "publication", "identifier": str(JOURNAL_ID)}


async def test_journal_get_accepts_an_issn(client, httpx_mock):
    httpx_mock.add_response(json={"items": [publication()]})
    record = await client.journals.get(JOURNAL_ISSN)
    assert any(entry.issn == JOURNAL_ISSN for entry in record.issns)
    query = {
        key: value for key, value in last_request(httpx_mock).url.params.multi_items()
    }
    assert query["identifier"] == JOURNAL_ISSN


async def test_unsupported_query_select_and_batch(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="free-text query"):
        await client.funders.search(query="cancer")
    with pytest.raises(ConfigurationError, match="field selection"):
        await client.funders.search(select=["id"])
    with pytest.raises(ConfigurationError, match="batch"):
        await client.funders.batch_get([57])
    assert httpx_mock.get_requests() == []


async def test_offset_window_allows_offsets_below_10000(client, httpx_mock):
    httpx_mock.add_response(json={"items": []})
    await client.funders.search(page=51, page_size=100)
    assert last_request(httpx_mock).url.params["offset"] == "5000"
    with pytest.raises(ConfigurationError, match="10000"):
        await client.funders.search(page=101, page_size=100)


async def test_exists_passes_identifier_and_checks_empty_items(client, httpx_mock):
    httpx_mock.add_response(status_code=200)
    assert await client.funders.exists(57) is True
    assert last_request(httpx_mock).url.params["identifier"] == "57"

    httpx_mock.add_response(status_code=405)
    httpx_mock.add_response(json={"items": []})
    assert await client.funders.exists(999) is False


def test_filter_criterion_converts_aware_datetime_to_utc():
    dt = datetime(2024, 6, 1, 14, 30, 0, tzinfo=timezone(timedelta(hours=2)))
    assert "2024-06-01T12:30:00Z" in filter_param({"date_modified_gte": dt})["filter"]


async def test_object_ids_iterate_stops_on_repeated_cursor(client, httpx_mock):
    httpx_mock.add_response(text="10,2024-01-01\n")
    httpx_mock.add_response(text="10,2024-01-01\n")
    entries = [e async for e in client.object_ids.iterate("funder", limit=1)]
    assert len(entries) == 2
    assert len(httpx_mock.get_requests()) == 2
