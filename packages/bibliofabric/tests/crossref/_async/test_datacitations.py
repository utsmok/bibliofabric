"""The beta /beta/datacitations route: request shape, paging, parsing."""

import httpx
import pytest

from bibliofabric.crossref import CrossrefClient
from bibliofabric.exceptions import APIError, ConfigurationError, ValidationError

ROUTE = "https://api.crossref.org/beta/datacitations"

CITATION = {
    "timestamp": "2002-07-25T03:52:51Z",
    "relation": "references",
    "subject": {
        "id": "10.1016/s0261-3794(01)00019-1",
        "type": "journal-article",
        "member": "78",
        "registration-agency": "Crossref",
    },
    "object": {
        "id": "10.3886/icpsr01132.v1",
        "type": "dataset",
        "registration-agency": "Crossref",
    },
}


def envelope(items, *, total, next_page):
    return {
        "status": "ok",
        "message-type": "data-citations-list",
        "message": {
            "total-results": total,
            "next-page": next_page,
            "items-per-page": len(items),
            "items": items,
        },
    }


async def test_search_sends_filters_beside_v1(httpx_mock, client):
    httpx_mock.add_response(json=envelope([CITATION], total=57, next_page=1))
    page = await client.data_citations.search(
        object_id="https://doi.org/10.3886/ICPSR01132.V1",
        member_id=78,
        relation="references",
        from_created_date="2002",
        until_created_date="2003-01",
        page_size=1,
    )
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/beta/datacitations"
    assert dict(request.url.params) == {
        "object-id": "10.3886/icpsr01132.v1",
        "member-id": "78",
        "relation": "references",
        "from-created-date": "2002",
        "until-created-date": "2003-01",
        "rows": "1",
        "mailto": "tester@example.org",
    }
    assert page.total == 57
    assert page.next_cursor == "1"
    assert page.page == 0
    citation = page.results[0]
    assert citation.relation == "references"
    assert citation.subject.member == "78"
    assert citation.object.registration_agency == "Crossref"
    assert citation.object.type == "dataset"


async def test_search_sends_an_explicit_page(httpx_mock, client):
    httpx_mock.add_response(json=envelope([CITATION], total=57, next_page=4))
    page = await client.data_citations.search(page_size=5, page=3)
    request = httpx_mock.get_requests()[0]
    assert request.url.params["page"] == "3"
    assert request.url.params["rows"] == "5"
    assert page.page == 3
    assert page.next_cursor == "4"


async def test_iterate_follows_next_page_until_null(httpx_mock, client):
    second = dict(CITATION, relation="is-supplemented-by")
    httpx_mock.add_response(
        url=f"{ROUTE}?subject-id=10.1/x&rows=1000&page=0&mailto=tester%40example.org",
        json=envelope([CITATION], total=2, next_page=1),
    )
    httpx_mock.add_response(
        url=f"{ROUTE}?subject-id=10.1/x&rows=1000&page=1&mailto=tester%40example.org",
        json=envelope([second], total=2, next_page=None),
    )
    relations = [
        citation.relation
        async for citation in client.data_citations.iterate(subject_id="10.1/X")
    ]
    assert relations == ["references", "is-supplemented-by"]
    assert len(httpx_mock.get_requests()) == 2


@pytest.mark.parametrize("cursor", [2, "2"])
async def test_iterate_resumes_from_a_page_cursor(httpx_mock, client, cursor):
    httpx_mock.add_response(json=envelope([], total=5, next_page=None))
    collected = [
        citation async for citation in client.data_citations.iterate(cursor=cursor)
    ]
    assert httpx_mock.get_requests()[0].url.params["page"] == "2"
    assert collected == []


async def test_iterate_stops_on_an_empty_page(httpx_mock, client):
    httpx_mock.add_response(json=envelope([], total=5, next_page=1))
    collected = [citation async for citation in client.data_citations.iterate()]
    assert collected == []
    assert len(httpx_mock.get_requests()) == 1


async def test_iterate_stops_when_next_page_does_not_advance(httpx_mock, client):
    # The beta route once repeated a page number; following it would loop forever.
    httpx_mock.add_response(json=envelope([CITATION], total=3, next_page=0))
    collected = [citation async for citation in client.data_citations.iterate()]
    assert [citation.relation for citation in collected] == ["references"]
    assert len(httpx_mock.get_requests()) == 1


async def test_iterate_respects_limit_and_reports_pages(httpx_mock, client):
    # Registering only page 0 makes a request to page 1 fail the test.
    httpx_mock.add_response(json=envelope([CITATION], total=3, next_page=1))
    pages = []
    collected = await client.data_citations.collect(
        limit=1, on_page=lambda number, next_page: pages.append((number, next_page))
    )
    assert [citation.relation for citation in collected] == ["references"]
    assert pages == [(0, 1)]
    assert len(httpx_mock.get_requests()) == 1


async def test_iterate_accepts_an_async_on_page(httpx_mock, client):
    httpx_mock.add_response(json=envelope([CITATION], total=1, next_page=None))
    pages = []

    async def record(number, next_page):
        pages.append((number, next_page))

    collected = [
        citation async for citation in client.data_citations.iterate(on_page=record)
    ]
    assert len(collected) == 1
    assert pages == [(0, None)]


async def test_iterate_skips_invalid_records_and_records_failures(httpx_mock, client):
    broken = dict(CITATION, subject="not-an-object")
    good = dict(CITATION, relation="is-supplemented-by")
    httpx_mock.add_response(json=envelope([broken, good], total=2, next_page=None))
    failures = []
    collected = [
        citation
        async for citation in client.data_citations.iterate(
            on_error="skip", failures=failures
        )
    ]
    assert [citation.relation for citation in collected] == ["is-supplemented-by"]
    assert len(failures) == 1
    assert failures[0][0] == broken
    assert isinstance(failures[0][1], ValidationError)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"page_size": 0},
        {"page_size": 1001},
        {"page_size": True},
        {"page": -1},
        {"page": True},
    ],
)
async def test_out_of_range_paging_raises(client, kwargs):
    with pytest.raises(ConfigurationError):
        await client.data_citations.search(**kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"page_size": 0},
        {"page_size": True},
        {"limit": -1},
        {"cursor": -1},
        {"cursor": "x"},
    ],
)
async def test_iterate_checks_arguments_before_any_request(httpx_mock, client, kwargs):
    with pytest.raises(ConfigurationError):
        client.data_citations.iterate(**kwargs)
    assert httpx_mock.get_requests() == []


@pytest.mark.parametrize("on_error", ["bogus", 1])
async def test_iterate_rejects_bad_on_error_before_any_request(
    httpx_mock, client, on_error
):
    with pytest.raises(ConfigurationError):
        client.data_citations.iterate(on_error=on_error)
    assert httpx_mock.get_requests() == []


async def test_iterate_with_limit_zero_sends_no_request(httpx_mock, client):
    collected = [citation async for citation in client.data_citations.iterate(limit=0)]
    assert collected == []
    assert httpx_mock.get_requests() == []


async def test_first_returns_the_first_match_or_none(httpx_mock, client):
    httpx_mock.add_response(json=envelope([], total=0, next_page=None))
    assert await client.data_citations.first() is None
    assert httpx_mock.get_requests()[0].url.params["rows"] == "1"

    httpx_mock.add_response(json=envelope([CITATION], total=1, next_page=None))
    found = await client.data_citations.first()
    assert found is not None
    assert found.relation == "references"


async def test_count_reads_total_from_one_row(httpx_mock, client):
    httpx_mock.add_response(json=envelope([CITATION], total=871230, next_page=1))
    assert await client.data_citations.count() == 871230
    assert httpx_mock.get_requests()[0].url.params["rows"] == "1"


async def test_count_returns_zero_without_a_total(httpx_mock, client):
    httpx_mock.add_response(json={"status": "ok", "message": {"items": []}})
    assert await client.data_citations.count() == 0
    assert httpx_mock.get_requests()[0].url.params["rows"] == "1"


async def test_missing_message_envelope_raises_api_error(httpx_mock, client):
    httpx_mock.add_response(json={"status": "error"})
    with pytest.raises(APIError) as raised:
        await client.data_citations.search()
    assert raised.value.response is not None
    assert raised.value.response.status_code == 200
    assert raised.value.request is not None


@pytest.mark.parametrize(
    ("key", "value"),
    [("total-results", True), ("total-results", "1.5"), ("next-page", "soon")],
)
async def test_non_integer_envelope_values_raise_api_error(
    httpx_mock, client, key, value
):
    body = envelope([CITATION], total=57, next_page=1)
    body["message"][key] = value
    httpx_mock.add_response(json=body)
    with pytest.raises(APIError):
        await client.data_citations.search()


async def test_malformed_record_raises_validation_error(httpx_mock, client):
    httpx_mock.add_response(
        json=envelope(
            [dict(CITATION, subject="not-an-object")], total=1, next_page=None
        )
    )
    with pytest.raises(ValidationError):
        await client.data_citations.search()


async def test_custom_base_url_prefix_is_kept(httpx_mock, settings):
    httpx_mock.add_response(json=envelope([CITATION], total=1, next_page=None))
    async with CrossrefClient(
        settings=settings, base_url="https://mirror.example.org/crossref/v1"
    ) as client:
        await client.data_citations.search(page_size=1)
    assert httpx_mock.get_requests()[0].url.path == "/crossref/beta/datacitations"


def test_on_response_captures_the_beta_rate_limit_header(client):
    client.on_response(httpx.Response(200, headers={"x-rate-limit": "3"}))
    assert client.last_rate_limit_headers == {"x-rate-limit": "3"}


def test_route_has_its_own_rate_class(client):
    request = httpx.Request("GET", f"{ROUTE}?rows=1")
    assert client.rate_class(request) == "datacitations"
