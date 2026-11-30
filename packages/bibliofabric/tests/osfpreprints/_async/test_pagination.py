"""Paging behavior: numbered pages, totals from ``links.meta``, no duplicates."""

from ..conftest import envelope, preprint_record


async def test_iterate_walks_numbered_pages_without_duplicates(client, httpx_mock):
    httpx_mock.add_response(
        json=envelope(
            [preprint_record("aaaaa_v1"), preprint_record("bbbbb_v1")],
            total=3,
            per_page=2,
        )
    )
    httpx_mock.add_response(
        json=envelope([preprint_record("ccccc_v1")], total=3, per_page=2)
    )
    seen = [record.id async for record in client.preprints.iterate(page_size=2)]
    assert seen == ["aaaaa_v1", "bbbbb_v1", "ccccc_v1"]
    paths = [request.url.path for request in httpx_mock.get_requests()]
    assert paths == ["/v2/preprints/", "/v2/preprints/"]
    assert dict(httpx_mock.get_requests()[1].url.params)["page"] == "2"


async def test_search_reports_the_total_and_no_cursor(client, httpx_mock):
    httpx_mock.add_response(json=envelope([], total=207068))
    page = await client.preprints.search()
    assert page.total == 207068
    assert page.next_cursor is None


async def test_collect_stops_at_the_limit(client, httpx_mock):
    httpx_mock.add_response(
        json=envelope(
            [preprint_record("aaaaa_v1"), preprint_record("bbbbb_v1")],
            total=3,
            per_page=2,
        )
    )
    records = await client.preprints.collect(limit=1, page_size=2)
    assert [record.id for record in records] == ["aaaaa_v1"]
    assert len(httpx_mock.get_requests()) == 1


async def test_count_uses_a_minimal_page(client, httpx_mock):
    httpx_mock.add_response(json=envelope([], total=32))
    assert await client.providers.count() == 32
    params = dict(httpx_mock.get_requests()[0].url.params)
    assert params == {"page": "1", "page[size]": "1"}
