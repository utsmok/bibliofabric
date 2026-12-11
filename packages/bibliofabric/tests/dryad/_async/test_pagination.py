"""Pagination: iterate over real-shaped envelopes, no duplicates, limits."""

import copy
import logging

from bibliofabric.dryad import DryadSearchFilters

from ..conftest import load_fixture

SEARCH_PAGE = load_fixture("search_page.json")
BROWSE_PAGE = load_fixture("browse_page.json")
DOI = "doi:10.5061/dryad.7rh4625"


def page_of(items: list[dict], *, page: int, per_page: int, total: int) -> dict:
    body = {
        "_links": {
            "self": {"href": f"/api/v2/search?q=x&page={page}&per_page={per_page}"},
        },
        "count": len(items),
        "total": total,
        "_embedded": {"stash:datasets": items},
    }
    if page < 2:
        body["_links"]["next"] = {
            "href": f"/api/v2/search?q=x&page={page + 1}&per_page={per_page}"
        }
    return body


def two_pages():
    return [
        {
            "json": page_of(
                SEARCH_PAGE["_embedded"]["stash:datasets"],
                page=1,
                per_page=2,
                total=3,
            )
        },
        {
            "json": page_of(
                [
                    dict(
                        SEARCH_PAGE["_embedded"]["stash:datasets"][0],
                        identifier="doi:10.5061/dryad.zz9",
                    ),
                ],
                page=2,
                per_page=2,
                total=3,
            )
        },
    ]


async def test_iterate_walks_pages_and_stops(client, httpx_mock):
    for response in two_pages():
        httpx_mock.add_response(**response)
    seen = [
        dataset.identifier async for dataset in client.datasets.iterate(page_size=2)
    ]
    assert seen == [
        "doi:10.5061/dryad.sn02v6xct",
        "doi:10.5061/dryad.cc2fqz6fd",
        "doi:10.5061/dryad.zz9",
    ]
    requests = httpx_mock.get_requests()
    assert [dict(r.url.params)["page"] for r in requests] == ["1", "2"]


async def test_iterate_limit_caps_records(client, httpx_mock):
    httpx_mock.add_response(**two_pages()[0])
    seen = [
        dataset.identifier
        async for dataset in client.datasets.iterate(page_size=2, limit=1)
    ]
    assert seen == ["doi:10.5061/dryad.sn02v6xct"]
    assert len(httpx_mock.get_requests()) == 1


async def test_iterate_without_query_hits_the_search_route(client, httpx_mock):
    httpx_mock.add_response(**two_pages()[0])
    ids = [d.identifier async for d in client.datasets.iterate(page_size=2, limit=1)]
    assert len(ids) == 1
    assert httpx_mock.get_requests()[0].url.path == "/api/v2/search"


async def test_search_with_filters_keeps_working_order(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    await client.datasets.search(
        DryadSearchFilters(subject="ecology"), query="climate", page_size=2
    )
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/api/v2/search"
    assert dict(request.url.params) == {
        "q": "climate",
        "subject": "ecology",
        "page": "1",
        "per_page": "2",
    }


async def test_browse_page_carries_total_and_meta(client, httpx_mock):
    httpx_mock.add_response(json=BROWSE_PAGE)
    page = await client.datasets.browse(page=1, page_size=2)
    assert page.total == BROWSE_PAGE["total"]
    assert page.page == 1
    assert page.results[0].identifier == DOI
    assert page.meta["count"] == BROWSE_PAGE["count"]
    assert page.next_cursor is None


async def test_browse_skip_logs_and_records_the_bad_record(client, httpx_mock, caplog):
    """A skipped record is logged like the core walk does, not dropped silently."""
    body = copy.deepcopy(BROWSE_PAGE)
    body["_embedded"]["stash:datasets"].insert(0, {"id": "not-an-int"})
    httpx_mock.add_response(json=body, headers={"content-type": "application/hal+json"})
    failures: list = []
    with caplog.at_level(logging.WARNING):
        page = await client.datasets.browse(
            page=1, page_size=2, on_error="skip", failures=failures
        )
    assert len(page.results) == 2
    assert all(record.id is not None for record in page.results)
    assert len(failures) == 1
    assert failures[0].model_name == "DryadDataset"
    assert "Skipping record" in caplog.text
