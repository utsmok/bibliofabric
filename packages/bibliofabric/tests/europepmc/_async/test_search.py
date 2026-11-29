"""Request shape and response parsing for the search resource (mocked)."""

from typing import Any

import pytest

from bibliofabric.europepmc import SearchResult
from bibliofabric.exceptions import APIError, ConfigurationError, ValidationError

from ..conftest import core_record, lite_record, load_fixture, search_envelope


async def test_search_sends_europepmc_params(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([lite_record()], hit_count=5_670_999))

    page = await client.search.search(query="cancer", result_type="lite", synonym=True)

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/search"
    assert request.url.params["query"] == "cancer"
    assert request.url.params["format"] == "json"
    assert request.url.params["resultType"] == "lite"
    assert request.url.params["synonym"] == "true"
    assert request.url.params["pageSize"] == "25"
    assert request.headers["Accept"] == "application/json"
    assert page.total == 5_670_999
    assert isinstance(page.results[0], SearchResult)


async def test_search_page_size_is_capped_at_1000(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([lite_record()]))
    await client.search.search(query="cancer", page_size=5000)
    assert httpx_mock.get_requests()[0].url.params["pageSize"] == "1000"


async def test_search_cursor_paging(httpx_mock, client):
    first = load_fixture("search_cursor_page1.json")
    httpx_mock.add_response(json=first)

    page = await client.search.search(query="cancer", cursor=first["nextCursorMark"])

    request = httpx_mock.get_requests()[0]
    assert request.url.params["cursorMark"] == first["nextCursorMark"]
    assert page.next_cursor == first["nextCursorMark"]
    assert page.total == first["hitCount"]


async def test_search_iterate_stops_on_repeated_cursor(httpx_mock, client):
    last_page = search_envelope([lite_record()], next_cursor_mark="SAME")
    done = search_envelope([], next_cursor_mark="SAME")
    httpx_mock.add_response(json=last_page)
    httpx_mock.add_response(json=done)

    records = [
        record async for record in client.search.iterate(query="cancer", page_size=25)
    ]

    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert requests[0].url.params["cursorMark"] == "*"
    assert requests[0].url.params["pageSize"] == "25"
    assert requests[1].url.params["cursorMark"] == "SAME"
    assert len(records) == 1


async def test_search_sort_is_sent_verbatim(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([lite_record()]))
    await client.search.search(query="cancer", sort="P_PDATE_D desc")
    assert httpx_mock.get_requests()[0].url.params["sort"] == "P_PDATE_D desc"


async def test_search_rejects_unknown_sort_field(client):
    with pytest.raises(ConfigurationError):
        client.search._normalize_sort("banana desc")


async def test_search_normalize_sort_joins_sequences_with_a_space(client):
    assert client.search._normalize_sort(["CITED", "desc"]) == "CITED desc"
    assert client.search._normalize_sort("PDATE asc") == "PDATE asc"


async def test_fields_endpoint(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("fields.json"))
    fields = await client.search.fields()
    assert "ACCESSION_ID" in fields
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/fields"


async def test_preprints_scope_the_query(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([lite_record(source="PPR")]))
    await client.preprints.search(query="nanodiamond")
    assert (
        httpx_mock.get_requests()[0].url.params["query"] == "SRC:PPR AND (nanodiamond)"
    )


async def test_preprints_without_query_searches_the_source(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([lite_record(source="PPR")]))
    await client.preprints.search()
    assert httpx_mock.get_requests()[0].url.params["query"] == "SRC:PPR"


async def test_search_post_sends_form_body(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([lite_record()], hit_count=42))

    page = await client.search.search_post(
        query="cancer", result_type="lite", synonym=True, cursor="AoIIP9Pb"
    )

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/searchPOST"
    body = request.content.decode()
    assert "query=cancer" in body
    assert "resultType=lite" in body
    assert "synonym=true" in body
    assert "cursorMark=AoIIP9Pb" in body
    assert "pageSize=25" in body
    assert request.headers["Content-Type"].startswith(
        "application/x-www-form-urlencoded"
    )
    assert page.total == 42
    assert isinstance(page.results[0], SearchResult)


async def test_search_post_iterate_stops_on_repeated_cursor(httpx_mock, client):
    last_page = search_envelope([lite_record()], next_cursor_mark="SAME")
    done = search_envelope([], next_cursor_mark="SAME")
    httpx_mock.add_response(json=last_page)
    httpx_mock.add_response(json=done)

    records = [
        record
        async for record in client.search.iterate_post(query="cancer", page_size=2)
    ]

    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert requests[0].url.path == "/europepmc/webservices/rest/searchPOST"
    assert len(records) == 1


async def test_search_sends_result_type_idlist(httpx_mock, client):
    httpx_mock.add_response(
        json=search_envelope([{"id": "23903748", "source": "MED"}], hit_count=5_670_999)
    )

    page = await client.search.search(query="cancer", result_type="idlist")

    request = httpx_mock.get_requests()[0]
    assert request.url.params["resultType"] == "idlist"
    assert request.url.params["format"] == "json"
    assert page.results[0].id == "23903748"


async def test_search_sort_list_is_joined_with_a_space(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([lite_record()]))

    await client.search.search(query="cancer", sort=["CITED", "desc"])

    assert httpx_mock.get_requests()[0].url.params["sort"] == "CITED desc"


async def test_search_error_bean_body_raises_api_error(httpx_mock, client):
    # An invalid resultType answers HTTP 200 with an XML errorBean body;
    # the client must raise, never return an empty page.
    httpx_mock.add_response(
        content=(
            '<?xml version="1.0" encoding="UTF-8"?>'
            "<errorBean><message>Invalid resultType provided. "
            'Please enter either "lite" or "core".</message></errorBean>'
        ),
        headers={"content-type": "application/xml"},
    )
    with pytest.raises(APIError):
        await client.search.search(query="cancer", result_type="lite")


async def test_search_bad_record_raises_validation_error_with_context(
    httpx_mock, client
):
    httpx_mock.add_response(json=search_envelope([lite_record(citedByCount="many")]))

    with pytest.raises(ValidationError) as error:
        await client.search.search(query="cancer", result_type="core")

    assert error.value.response is not None
    assert error.value.response.status_code == 200
    assert error.value.request is not None


async def test_search_post_rejects_unknown_on_error(client):
    bad: Any = "ignore"
    with pytest.raises(ConfigurationError, match="on_error"):
        await client.search.search_post(query="cancer", on_error=bad)


async def test_iterate_post_rejects_unknown_on_error(client):
    bad: Any = "ignore"
    with pytest.raises(ConfigurationError, match="on_error"):
        [
            record
            async for record in client.search.iterate_post(query="cancer", on_error=bad)
        ]


async def test_iterate_post_limit_zero_sends_no_request(httpx_mock, client):
    records = [
        record async for record in client.search.iterate_post(query="cancer", limit=0)
    ]
    assert records == []
    assert httpx_mock.get_requests() == []


def test_search_exists_is_unsupported(httpx_mock, client):
    with pytest.raises(ConfigurationError, match="client.articles.exists"):
        client.search.exists("PMC13810549")
    assert httpx_mock.get_requests() == []


def test_search_get_is_unsupported(httpx_mock, client):
    with pytest.raises(ConfigurationError, match="client.articles.get"):
        client.search.get("PMC13810549")
    assert httpx_mock.get_requests() == []


async def test_search_batch_get_is_unsupported(httpx_mock, client):
    with pytest.raises(ConfigurationError, match="EXT_ID"):
        await client.search.batch_get(["23903748"])
    assert httpx_mock.get_requests() == []


async def test_preprints_get_fetches_the_article_route(httpx_mock, client):
    httpx_mock.add_response(json=core_record(record_id="PPR1380554", source="PPR"))

    record = await client.preprints.get("PPR1380554")

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/article/PPR/PPR1380554"
    assert request.url.params["resultType"] == "core"
    assert record.id == "PPR1380554"


@pytest.mark.parametrize(
    "id",
    [
        "PPR:PPR1380554",
        "PPR/PPR1380554",
        "https://europepmc.org/article/PPR/PPR1380554",
    ],
)
async def test_preprints_get_accepts_prefixed_and_url_ids(httpx_mock, client, id):
    httpx_mock.add_response(json=core_record(record_id="PPR1380554", source="PPR"))

    await client.preprints.get(id)

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/article/PPR/PPR1380554"


async def test_preprints_get_rejects_another_source(client):
    with pytest.raises(ConfigurationError, match="client.articles.get"):
        await client.preprints.get("MED:23903748")


async def test_preprints_exists_is_false_on_404(httpx_mock, client):
    httpx_mock.add_response(status_code=404, json={"error": "not found"})
    assert await client.preprints.exists("PPR1380554") is False


async def test_preprints_batch_get_is_unsupported(httpx_mock, client):
    with pytest.raises(ConfigurationError, match=r"get\(\) per id"):
        await client.preprints.batch_get(["PPR1380554"])
    assert httpx_mock.get_requests() == []


async def test_iterate_post_negative_limit_raises(client):
    with pytest.raises(ConfigurationError):
        [
            record
            async for record in client.search.iterate_post(query="cancer", limit=-1)
        ]


async def test_iterate_post_calls_on_page(httpx_mock, client):
    httpx_mock.add_response(
        json=search_envelope([lite_record()], next_cursor_mark="AoIIPnext")
    )
    httpx_mock.add_response(json=search_envelope([]))

    pages: list[tuple[int, str | None]] = []

    def checkpoint(number: int, cursor: str | None) -> None:
        pages.append((number, cursor))

    async for _ in client.search.iterate_post(
        query="cancer", page_size=1, on_page=checkpoint
    ):
        pass

    assert pages == [(1, "AoIIPnext"), (2, None)]


async def test_preprints_count_scopes_the_query(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([], hit_count=0))
    await client.preprints.count(query="nanodiamond OR graphene")
    assert (
        httpx_mock.get_requests()[0].url.params["query"]
        == "SRC:PPR AND (nanodiamond OR graphene)"
    )


async def test_preprints_search_post_scopes_the_query(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([lite_record(source="PPR")]))
    await client.preprints.search_post(query="nanodiamond OR graphene")
    body = httpx_mock.get_requests()[0].content.decode()
    assert "query=SRC%3APPR+AND+%28nanodiamond+OR+graphene%29" in body


async def test_preprints_iterate_post_scopes_the_query(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([]))
    records = [
        record async for record in client.preprints.iterate_post(query="nanodiamond")
    ]
    body = httpx_mock.get_requests()[0].content.decode()
    assert "query=SRC%3APPR+AND+%28nanodiamond%29" in body
    assert records == []


async def test_preprints_wrap_or_queries_in_parentheses(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([lite_record(source="PPR")]))
    await client.preprints.search(query="nanodiamond OR graphene")
    assert (
        httpx_mock.get_requests()[0].url.params["query"]
        == "SRC:PPR AND (nanodiamond OR graphene)"
    )
