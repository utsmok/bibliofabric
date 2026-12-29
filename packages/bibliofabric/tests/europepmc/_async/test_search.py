"""Request shape and response parsing for the search resource (mocked)."""

from typing import Any

import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError, ValidationError
from bibliofabric.europepmc import Article

from ..conftest import (
    core_record,
    lite_record,
    load_fixture,
    miss_envelope,
    search_envelope,
)


async def test_search_sends_europepmc_params(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([lite_record()], hit_count=5_670_999))

    page = await client.articles.search(
        query="cancer", result_type="lite", synonym=True
    )

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/search"
    assert request.url.params["query"] == "cancer"
    assert request.url.params["format"] == "json"
    assert request.url.params["resultType"] == "lite"
    assert request.url.params["synonym"] == "true"
    assert request.url.params["pageSize"] == "25"
    assert request.headers["Accept"] == "application/json"
    assert page.total == 5_670_999
    assert isinstance(page.results[0], Article)


async def test_search_page_size_is_capped_at_1000(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([lite_record()]))
    await client.articles.search(query="cancer", page_size=5000)
    assert httpx_mock.get_requests()[0].url.params["pageSize"] == "1000"


async def test_search_cursor_paging(httpx_mock, client):
    first = load_fixture("search_cursor_page1.json")
    httpx_mock.add_response(json=first)

    page = await client.articles.search(query="cancer", cursor=first["nextCursorMark"])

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
        record async for record in client.articles.iterate(query="cancer", page_size=25)
    ]

    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert requests[0].url.params["cursorMark"] == "*"
    assert requests[0].url.params["pageSize"] == "25"
    assert requests[1].url.params["cursorMark"] == "SAME"
    assert len(records) == 1


@pytest.mark.parametrize(
    ("sort", "expected"),
    [
        pytest.param("P_PDATE_D desc", "P_PDATE_D desc", id="verbatim_string"),
        pytest.param(["CITED", "desc"], "CITED desc", id="list_joined_with_space"),
    ],
)
async def test_search_sort_is_sent_normalized(httpx_mock, client, sort, expected):
    httpx_mock.add_response(json=search_envelope([lite_record()]))
    await client.articles.search(query="cancer", sort=sort)
    assert httpx_mock.get_requests()[0].url.params["sort"] == expected


async def test_search_rejects_unknown_sort_field(client):
    with pytest.raises(ConfigurationError):
        client.articles._normalize_sort("banana desc")


async def test_search_normalize_sort_joins_sequences_with_a_space(client):
    assert client.articles._normalize_sort(["CITED", "desc"]) == "CITED desc"
    assert client.articles._normalize_sort("PDATE asc") == "PDATE asc"


async def test_fields_endpoint(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("fields.json"))
    terms = await client.articles.index_terms()
    assert "ACCESSION_ID" in terms
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/fields"


@pytest.mark.parametrize(
    ("call", "query"),
    [
        pytest.param(
            lambda client: client.preprints.search(query="nanodiamond"),
            "nanodiamond",
            id="search",
        ),
        pytest.param(
            lambda client: client.preprints.count(query="nanodiamond OR graphene"),
            "nanodiamond OR graphene",
            id="count",
        ),
    ],
)
async def test_preprints_scope_the_query(httpx_mock, client, call, query):
    httpx_mock.add_response(json=search_envelope([lite_record(source="PPR")]))
    await call(client)
    assert httpx_mock.get_requests()[0].url.params["query"] == f"SRC:PPR AND ({query})"


async def test_preprints_without_query_searches_the_source(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([lite_record(source="PPR")]))
    await client.preprints.search()
    assert httpx_mock.get_requests()[0].url.params["query"] == "SRC:PPR"


async def test_search_post_sends_form_body(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([lite_record()], hit_count=42))

    page = await client.articles.search_post(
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
    assert isinstance(page.results[0], Article)


async def test_search_post_iterate_stops_on_repeated_cursor(httpx_mock, client):
    last_page = search_envelope([lite_record()], next_cursor_mark="SAME")
    done = search_envelope([], next_cursor_mark="SAME")
    httpx_mock.add_response(json=last_page)
    httpx_mock.add_response(json=done)

    records = [
        record
        async for record in client.articles.iterate_post(query="cancer", page_size=2)
    ]

    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert requests[0].url.path == "/europepmc/webservices/rest/searchPOST"
    assert len(records) == 1


async def test_search_sends_result_type_idlist(httpx_mock, client):
    httpx_mock.add_response(
        json=search_envelope([{"id": "23903748", "source": "MED"}], hit_count=5_670_999)
    )

    page = await client.articles.search(query="cancer", result_type="idlist")

    request = httpx_mock.get_requests()[0]
    assert request.url.params["resultType"] == "idlist"
    assert request.url.params["format"] == "json"
    assert page.results[0].id == "23903748"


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
        await client.articles.search(query="cancer", result_type="lite")


async def test_search_bad_record_raises_validation_error_with_context(
    httpx_mock, client
):
    httpx_mock.add_response(json=search_envelope([lite_record(citedByCount="many")]))

    with pytest.raises(ValidationError) as error:
        await client.articles.search(query="cancer", result_type="core")

    assert error.value.response is not None
    assert error.value.response.status_code == 200
    assert error.value.request is not None


bad_on_error: Any = "ignore"


@pytest.mark.parametrize(
    "call",
    [
        lambda client: client.articles.search_post(
            query="cancer", on_error=bad_on_error
        ),
        lambda client: anext(
            client.articles.iterate_post(query="cancer", on_error=bad_on_error)
        ),
    ],
    ids=["search_post", "iterate_post"],
)
async def test_post_entries_reject_unknown_on_error(client, call):
    with pytest.raises(ConfigurationError, match="on_error"):
        await call(client)


async def test_iterate_post_limit_zero_sends_no_request(httpx_mock, client):
    records = [
        record async for record in client.articles.iterate_post(query="cancer", limit=0)
    ]
    assert records == []
    assert httpx_mock.get_requests() == []


@pytest.mark.parametrize(
    "call",
    [
        lambda client: client.articles.batch_get(["23903748"]),
        lambda client: client.preprints.batch_get(["PPR1380554"]),
    ],
    ids=["articles", "preprints"],
)
async def test_batch_get_is_unsupported(httpx_mock, client, call):
    with pytest.raises(ConfigurationError, match=r"get\(\) per id"):
        await call(client)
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


async def test_get_unknown_id_raises_not_found_on_200(httpx_mock, client):
    """A 200 miss envelope (``errorList``, no record) raises NotFoundError."""
    httpx_mock.add_response(json=miss_envelope())
    with pytest.raises(NotFoundError, match="no article"):
        await client.articles.get("MED:99999999")


async def test_exists_is_false_on_200_miss_envelope(httpx_mock, client):
    httpx_mock.add_response(json=miss_envelope())
    assert await client.articles.exists("MED:99999999") is False


async def test_preprints_get_unknown_id_raises_not_found_on_200(httpx_mock, client):
    httpx_mock.add_response(json=miss_envelope())
    with pytest.raises(NotFoundError, match="no article"):
        await client.preprints.get("PPR9999999")


async def test_preprints_inherited_routes_are_guarded(httpx_mock, client):
    with pytest.raises(ConfigurationError, match="full_text_xml"):
        await client.preprints.full_text_xml("PPR1380554")
    with pytest.raises(ConfigurationError, match="full_text"):
        await client.preprints.full_text("PPR1380554")
    with pytest.raises(ConfigurationError, match="references"):
        await client.preprints.references("PPR1380554")
    with pytest.raises(ConfigurationError, match="citations"):
        await client.preprints.citations("PPR1380554")
    assert httpx_mock.get_requests() == []


async def test_preprints_exists_is_false_on_404(httpx_mock, client):
    httpx_mock.add_response(status_code=404, json={"error": "not found"})
    assert await client.preprints.exists("PPR1380554") is False


async def test_iterate_post_negative_limit_raises(client):
    with pytest.raises(ConfigurationError):
        [
            record
            async for record in client.articles.iterate_post(query="cancer", limit=-1)
        ]


async def test_iterate_post_calls_on_page(httpx_mock, client):
    httpx_mock.add_response(
        json=search_envelope([lite_record()], next_cursor_mark="AoIIPnext")
    )
    httpx_mock.add_response(json=search_envelope([]))

    pages: list[tuple[int, str | None]] = []

    def checkpoint(number: int, cursor: str | None) -> None:
        pages.append((number, cursor))

    async for _ in client.articles.iterate_post(
        query="cancer", page_size=1, on_page=checkpoint
    ):
        pass

    assert pages == [(1, "AoIIPnext"), (2, None)]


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
