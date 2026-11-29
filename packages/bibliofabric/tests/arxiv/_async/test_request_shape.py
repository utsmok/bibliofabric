"""Outgoing request shape, paging, id lookups, and guards."""

from typing import Any, cast

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError, ValidationError

from ..conftest import entry, feed, load_fixture

TWO = load_fixture("two_entries.xml")


def params(request) -> dict[str, str]:
    return dict(request.url.params)


async def test_search_sends_query_sort_and_paging(client, httpx_mock):
    httpx_mock.add_response(text=feed(entry("2003.04590v2"), total=1))
    page = await client.query.search(
        query="au:hickey AND cat:cs.DL",
        sort="submitted_date:desc",
        offset=20,
        page_size=10,
    )
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/api/query"
    assert request.headers["accept"] == "application/atom+xml"
    assert params(request) == {
        "search_query": "au:hickey AND cat:cs.DL",
        "sortBy": "submittedDate",
        "sortOrder": "descending",
        "start": "20",
        "max_results": "10",
    }
    assert page.total == 1
    assert page.page == 3
    assert page.results[0].versioned_id == "2003.04590v2"


async def test_get_normalizes_the_id_and_raises_on_an_empty_feed(client, httpx_mock):
    httpx_mock.add_response(text=TWO)
    record = await client.query.get("arXiv:1706.03762")
    assert params(httpx_mock.get_requests()[-1])["id_list"] == "1706.03762"
    assert record.versioned_id is not None
    httpx_mock.add_response(text=feed(total=0))
    with pytest.raises(NotFoundError):
        await client.query.get("9999.99999")


async def test_batch_get_maps_entries_back_to_the_requested_ids(client, httpx_mock):
    httpx_mock.add_response(text=TWO)
    found = await client.query.batch_get(
        ["https://arxiv.org/abs/1706.03762v7", "hep-th/9711200", "2501.00001"]
    )
    request = httpx_mock.get_requests()[-1]
    assert params(request)["id_list"] == "1706.03762v7,hep-th/9711200,2501.00001"
    assert params(request)["max_results"] == "3"
    assert found["1706.03762v7"].title == "Attention Is All You Need"
    assert found["hep-th/9711200"].version_number == 3
    assert "2501.00001" not in found


async def test_old_style_id_with_version_is_rejected_before_sending(client):
    # arXiv answers HTTP 500 for these (verified 2026-11-28).
    with pytest.raises(ConfigurationError, match="hep-th/9711200v1"):
        await client.query.get("hep-th/9711200v1")


async def test_iterate_pages_until_the_total(client, httpx_mock):
    httpx_mock.add_response(text=feed(entry("1v1") + entry("2v1"), total=3))
    httpx_mock.add_response(text=feed(entry("3v1"), total=3, start=2))
    ids = [
        record.versioned_id
        async for record in client.query.iterate(query="all:x", page_size=2)
    ]
    assert ids == ["1v1", "2v1", "3v1"]
    starts = [params(request)["start"] for request in httpx_mock.get_requests()]
    assert starts == ["0", "2"]


async def test_iterate_stops_at_the_limit(client, httpx_mock):
    httpx_mock.add_response(text=feed(entry("1v1") + entry("2v1"), total=50))
    ids = [r.versioned_id async for r in client.query.iterate(query="all:x", limit=2)]
    assert ids == ["1v1", "2v1"]
    assert params(httpx_mock.get_requests()[-1])["max_results"] == "2"


async def test_count_reads_the_total_with_one_result(client, httpx_mock):
    httpx_mock.add_response(text=feed(entry("1v1"), total=189477))
    assert await client.query.count(query="all:electron") == 189477
    assert params(httpx_mock.get_requests()[-1])["max_results"] == "1"


@pytest.mark.parametrize(
    "kwargs",
    [
        {},
        {"query": "all:x", "page_size": 0},
        {"query": "all:x", "page_size": 2001},
        {"query": "all:x", "offset": 29_995, "page_size": 10},
        {"query": "all:x", "sort": "citations"},
        {"query": "all:x", "sort": "submitted_date:up"},
    ],
)
async def test_guards_reject_bad_arguments(client, kwargs):
    with pytest.raises(ConfigurationError):
        await client.query.search(**kwargs)


async def test_http_400_error_feed_becomes_configuration_error(client, httpx_mock):
    httpx_mock.add_response(status_code=400, text=load_fixture("error_bad_id.xml"))
    with pytest.raises(ConfigurationError, match="incorrect id format") as excinfo:
        await client.query.search(query="all:broken[query")
    assert excinfo.value.response is not None
    assert excinfo.value.response.status_code == 400


async def test_http_400_with_an_html_body_is_an_api_error(client, httpx_mock):
    httpx_mock.add_response(status_code=400, text="<html>no feed here</html>")
    with pytest.raises(APIError, match="not an Atom feed") as excinfo:
        await client.query.search(query="all:broken[query")
    assert excinfo.value.response is not None
    assert excinfo.value.response.status_code == 400


async def test_an_html_page_is_an_api_error(client, httpx_mock):
    httpx_mock.add_response(text="<html><body>maintenance</body></html>")
    with pytest.raises(APIError, match="not an Atom feed"):
        await client.query.search(query="all:electron")


async def test_batch_get_drops_blank_ids(client, httpx_mock):
    httpx_mock.add_response(text=TWO)
    found = await client.query.batch_get(
        ["1706.03762v7", "", "   ", "arXiv:", "hep-th/9711200"]
    )
    assert params(httpx_mock.get_requests()[-1])["id_list"] == (
        "1706.03762v7,hep-th/9711200"
    )
    assert set(found) == {"1706.03762v7", "hep-th/9711200"}


async def test_search_drops_blank_ids_from_the_id_list(client, httpx_mock):
    httpx_mock.add_response(text=TWO)
    await client.query.search(ids=["1706.03762", "", "   ", "arXiv:hep-th/9711200"])
    assert params(httpx_mock.get_requests()[-1])["id_list"] == (
        "1706.03762,hep-th/9711200"
    )


async def test_search_rejects_more_than_batch_size_ids(client, httpx_mock):
    ids = [f"2501.{number:05d}" for number in range(1, 102)]
    with pytest.raises(ConfigurationError, match="batch_get"):
        await client.query.search(ids=ids)
    assert httpx_mock.get_requests() == []


async def test_batch_get_keeps_the_newest_version_for_a_base_id(client, httpx_mock):
    httpx_mock.add_response(
        text=feed(entry("1706.03762v1") + entry("1706.03762v7"), total=2)
    )
    found = await client.query.batch_get(["1706.03762v1", "1706.03762"])
    assert found["1706.03762"].version_number == 7
    assert found["1706.03762v1"].version_number == 1


async def test_iterate_with_limit_zero_sends_no_request(client, httpx_mock):
    records = [r async for r in client.query.iterate(query="all:x", limit=0)]
    assert records == []
    assert httpx_mock.get_requests() == []


async def test_iterate_rejects_a_negative_limit(client):
    with pytest.raises(ConfigurationError, match="limit"):
        async for _ in client.query.iterate(query="all:x", limit=-1):
            pass


async def test_iterate_checks_page_size_despite_a_small_limit(client):
    with pytest.raises(ConfigurationError, match="page_size"):
        async for _ in client.query.iterate(query="all:x", page_size=2001, limit=5):
            pass


async def test_iterate_stops_on_a_partial_page(client, httpx_mock):
    # Four records for a page of ten: iteration stops instead of resuming
    # past the records the feed answered (old code jumped to start=10).
    httpx_mock.add_response(
        text=feed(entry("1v1") + entry("2v1") + entry("3v1") + entry("4v1"), total=50)
    )
    records = [
        r.versioned_id async for r in client.query.iterate(query="all:x", page_size=10)
    ]
    assert records == ["1v1", "2v1", "3v1", "4v1"]
    assert [params(request)["start"] for request in httpx_mock.get_requests()] == ["0"]


async def test_iterate_advances_start_by_the_record_count(client, httpx_mock):
    # Two pages of two asked: the second page starts at 2, the number of
    # records answered so far, and its single record (a short page) ends
    # the harvest.
    httpx_mock.add_response(text=feed(entry("1v1") + entry("2v1"), total=3))
    httpx_mock.add_response(text=feed(entry("3v1"), total=3, start=2))
    records = [
        r.versioned_id async for r in client.query.iterate(query="all:x", page_size=2)
    ]
    assert records == ["1v1", "2v1", "3v1"]
    assert [params(request)["start"] for request in httpx_mock.get_requests()] == [
        "0",
        "2",
    ]


async def test_iterate_chunks_ids_by_batch_size(client, httpx_mock):
    ids = [f"2501.{number:05d}" for number in range(1, 251)]
    for _ in range(3):
        httpx_mock.add_response(text=feed(total=0))
    records = [r async for r in client.query.iterate(ids=ids)]
    assert records == []
    counts = [
        len(params(request)["id_list"].split(","))
        for request in httpx_mock.get_requests()
    ]
    assert counts == [100, 100, 50]


async def test_bogus_on_error_raises_before_any_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="on_error"):
        await client.query.search(query="all:x", on_error="bogus")
    with pytest.raises(ConfigurationError, match="on_error"):
        async for _ in client.query.iterate(query="all:x", on_error="bogus"):
            pass
    with pytest.raises(ConfigurationError, match="on_error"):
        await client.query.batch_get(["1706.03762"], on_error="bogus")
    assert httpx_mock.get_requests() == []


async def test_get_sends_the_lowercased_id_list(client, httpx_mock):
    httpx_mock.add_response(text=feed(entry("1706.03762v7"), total=1))
    await client.query.get("arXiv:1706.03762V1")
    assert params(httpx_mock.get_requests()[-1])["id_list"] == "1706.03762v1"


def test_validation_skip_records_failures(client):
    response = httpx.Response(200)
    records = [
        {"id": "http://arxiv.org/abs/1v1", "title": "ok"},
        {"id": "http://arxiv.org/abs/2v1", "title": "broken", "authors": 5},
    ]
    failures: list[ValidationError] = []
    entries = client.query._validate_records(
        records, on_error="skip", failures=failures, response=response
    )
    assert [entry.versioned_id for entry in entries] == ["1v1"]
    error = failures[0]
    assert isinstance(error, ValidationError)
    assert cast(dict[str, Any], error.raw)["id"] == "http://arxiv.org/abs/2v1"
    with pytest.raises(ValidationError) as excinfo:
        client.query._validate_records(
            records, on_error="raise", failures=None, response=response
        )
    assert excinfo.value.response is response
    assert excinfo.value.request is None  # the response is detached
