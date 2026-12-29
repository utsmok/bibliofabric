"""Outgoing request shape: paths, params, headers, batching, guards."""

import json
import logging
from functools import partial
from typing import Any, cast

import pytest

from bibliofabric import (
    APIError,
    AuthError,
    ConfigurationError,
    NotFoundError,
    ValidationError,
)
from bibliofabric.semanticscholar import (
    PaperMatch,
    PaperSearchFilters,
    SemanticScholarClient,
    SemanticScholarSettings,
)

from ..conftest import (
    author,
    list_envelope,
    load_fixture,
    paper,
    search_envelope,
)

PAPER = load_fixture("paper.json")
PAGE = load_fixture("search.json")
CITATIONS = load_fixture("citations.json")
AUTHOR = load_fixture("author.json")
AUTHOR_SEARCH = load_fixture("author_search.json")
REC = load_fixture("rec_forpaper.json")
RELEASES = load_fixture("release_list.json")
RELEASE = load_fixture("release_latest.json")
BULK = load_fixture("bulk_search.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_get_paper_by_doi_id_form(client, httpx_mock):
    httpx_mock.add_response(json=PAPER)
    record = await client.papers.get("DOI:10.1038/nature12373")
    assert record.paper_id == PAPER["paperId"]
    request = last_request(httpx_mock)
    assert request.url.path == "/graph/v1/paper/DOI:10.1038/nature12373"


async def test_get_paper_normalizes_a_doi_resolver_url(client, httpx_mock):
    httpx_mock.add_response(json=PAPER)
    record = await client.papers.get("https://doi.org/10.1038/nature12373")
    assert record.paper_id == PAPER["paperId"]
    assert (
        last_request(httpx_mock).url.path == "/graph/v1/paper/DOI:10.1038/nature12373"
    )


async def test_get_paper_keeps_a_bare_doi_verbatim(client, httpx_mock):
    httpx_mock.add_response(json=PAPER)
    await client.papers.get("10.1038/nature12373")
    assert last_request(httpx_mock).url.path == "/graph/v1/paper/10.1038/nature12373"


async def test_citations_normalize_the_id_too(client, httpx_mock):
    httpx_mock.add_response(json=list_envelope([{"citingPaper": paper("P1")}]))
    await client.papers.citations("https://doi.org/10.1038/nature12373", page_size=5)
    assert last_request(httpx_mock).url.path == (
        "/graph/v1/paper/DOI:10.1038/nature12373/citations"
    )


async def test_batch_get_normalizes_resolver_urls(client, httpx_mock):
    httpx_mock.add_response(json=[paper("DOI:10.1038/nature12373")])
    results = await client.papers.batch_get(
        ["https://doi.org/10.1038/nature12373", "ARXIV:2106.15928"]
    )
    assert json.loads(last_request(httpx_mock).read()) == {
        "ids": ["DOI:10.1038/nature12373", "ARXIV:2106.15928"]
    }
    assert "ARXIV:2106.15928" not in results
    assert results["DOI:10.1038/nature12373"].paper_id == "DOI:10.1038/nature12373"


@pytest.mark.parametrize(
    ("resource", "site_url", "expected_path", "response"),
    [
        pytest.param(
            "papers",
            "https://www.semanticscholar.org/paper/Attention-Is-All-You-Need"
            "/204e3073870fae3d05bcbc2f6a4e753039f8f863",
            "/graph/v1/paper/204e3073870fae3d05bcbc2f6a4e753039f8f863",
            PAPER,
            id="paper",
        ),
        pytest.param(
            "authors",
            "https://www.semanticscholar.org/author/Some-Author/144219281",
            "/graph/v1/author/144219281",
            AUTHOR,
            id="author",
        ),
    ],
)
async def test_get_unwraps_a_site_url(
    client, httpx_mock, resource, site_url, expected_path, response
):
    httpx_mock.add_response(json=response)
    await getattr(client, resource).get(site_url)
    assert last_request(httpx_mock).url.path == expected_path


async def test_get_paper_keeps_a_url_prefixed_id_verbatim(client, httpx_mock):
    httpx_mock.add_response(json=PAPER)
    await client.papers.get("URL:https://example.org/paper")
    assert (
        last_request(httpx_mock).url.path
        == "/graph/v1/paper/URL:https://example.org/paper"
    )


async def test_batch_get_unwraps_site_urls(client, httpx_mock):
    httpx_mock.add_response(
        json=[
            paper("204e3073870fae3d05bcbc2f6a4e753039f8f863"),
            paper("10.1038/nature12373"),
        ]
    )
    results = await client.papers.batch_get(
        [
            "https://semanticscholar.org/paper/x/204e3073870fae3d05bcbc2f6a4e753039f8f863",
            "10.1038/nature12373",
        ]
    )
    assert json.loads(last_request(httpx_mock).read()) == {
        "ids": ["204e3073870fae3d05bcbc2f6a4e753039f8f863", "10.1038/nature12373"]
    }
    assert set(results) == {
        "204e3073870fae3d05bcbc2f6a4e753039f8f863",
        "10.1038/nature12373",
    }


async def test_author_batch_get_unwraps_site_urls(client, httpx_mock):
    httpx_mock.add_response(json=[author("144219281")])
    results = await client.authors.batch_get(
        ["https://www.semanticscholar.org/author/Some-Author/144219281", "144219282"]
    )
    assert json.loads(last_request(httpx_mock).read()) == {
        "ids": ["144219281", "144219282"]
    }
    assert set(results) == {"144219281"}
    assert results["144219281"].author_id == "144219281"


async def test_get_sends_fields_param(client, httpx_mock):
    httpx_mock.add_response(json=PAPER)
    await client.papers.get("DOI:10.1038/nature12373", select=["title", "year"])
    assert last_params(httpx_mock) == {"fields": "title,year"}


@pytest.mark.parametrize(
    ("resource", "route", "paper_id", "error"),
    [
        pytest.param(
            "papers",
            "get",
            "DOI:10.1038/does-not-exist",
            "Paper with id DOI:10.x not found",
            id="get",
        ),
        pytest.param(
            "patents",
            "outbound_citations",
            "DOI:10.1038/nature12373",
            "Not found",
            id="patent-outbound-citations",
        ),
    ],
)
async def test_a_404_answer_raises_not_found(
    client, httpx_mock, resource, route, paper_id, error
):
    """A 404 maps to NotFoundError; on the patent outbound-citations route
    a 404 means no patent cites the paper."""
    httpx_mock.add_response(json={"error": error}, status_code=404)
    with pytest.raises(NotFoundError):
        await getattr(getattr(client, resource), route)(paper_id)


async def test_api_key_header_present_when_set(httpx_mock):
    settings = SemanticScholarSettings(
        _env_file=None,
        api_key="test-key-value",
        max_requests_per_second=1_000_000.0,
        max_retries=0,
        timeout=5.0,
    )
    httpx_mock.add_response(json=PAPER)
    client = SemanticScholarClient(settings=settings)
    async with client:
        await client.papers.get("DOI:10.1038/nature12373")
    request = httpx_mock.get_requests()[0]
    assert request.headers["x-api-key"] == "test-key-value"


async def test_no_api_key_header_without_key(client, httpx_mock):
    httpx_mock.add_response(json=PAPER)
    await client.papers.get("DOI:10.1038/nature12373")
    assert "x-api-key" not in last_request(httpx_mock).headers


async def test_blank_api_key_sends_no_header(httpx_mock):
    """A whitespace-only key counts as no key; an empty header earns a 403."""
    settings = SemanticScholarSettings(
        _env_file=None,
        api_key="   ",
        max_requests_per_second=1_000_000.0,
        max_retries=0,
        timeout=5.0,
    )
    httpx_mock.add_response(json=PAPER)
    async with SemanticScholarClient(settings=settings) as blank_keyed:
        await blank_keyed.papers.get("DOI:10.1038/nature12373")
    assert "x-api-key" not in last_request(httpx_mock).headers


async def test_search_maps_query_filters_offset_pagesize(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    page = await client.papers.search(
        PaperSearchFilters(year="2020-2023", min_citation_count=50),
        query="photosynthesis",
        select=["title", "year", "citationCount"],
        page=2,
        page_size=5,
    )
    assert page.total == PAGE["total"]
    assert page.next_cursor == str(PAGE["next"])
    assert last_request(httpx_mock).url.path == "/graph/v1/paper/search"
    assert last_params(httpx_mock) == {
        "limit": "5",
        "offset": "5",
        "query": "photosynthesis",
        "fields": "title,year,citationCount",
        "year": "2020-2023",
        "minCitationCount": "50",
    }


@pytest.mark.parametrize(
    ("resource", "page"),
    [
        pytest.param("papers", 2000, id="paper"),
        pytest.param("authors", 10_000, id="author"),
    ],
)
async def test_search_rejects_offset_past_cap(client, resource, page):
    # The window cap fires first: offset + page size already reaches 10,000.
    with pytest.raises(ConfigurationError, match=r"caps \w+/search at"):
        await getattr(client, resource).search(query="x", page=page)


async def test_search_rejects_an_offset_past_the_offset_cap(client):
    """An offset past max_offset whose window still fits raises the offset message."""
    with pytest.raises(ConfigurationError, match="max_offset"):
        await client.papers.search(query="x", page=992, page_size=10)


@pytest.mark.parametrize(
    ("resource", "page", "page_size", "message"),
    [
        pytest.param("papers", 100, 100, r"caps paper/search at", id="paper-search"),
        pytest.param("authors", 10, 1000, r"caps author/search at", id="author-search"),
    ],
)
async def test_search_rejects_a_window_reaching_the_cap(
    client, httpx_mock, resource, page, page_size, message
):
    """The API rejects a request whose ``offset + page size`` reaches 10,000."""
    with pytest.raises(ConfigurationError, match=message):
        await getattr(client, resource).search(
            query="x", page=page, page_size=page_size
        )
    assert not httpx_mock.get_requests()


async def test_window_error_names_the_bulk_alternative(client):
    with pytest.raises(ConfigurationError, match="bulk token route"):
        await client.papers.search(query="x", page=100, page_size=100)


async def test_bulk_search_first_and_continuation(client, httpx_mock):
    httpx_mock.add_response(json=BULK)
    page = await client.papers.bulk_search(
        query="crispr", select=["title", "year"], params={"sort": "publicationDate:asc"}
    )
    assert page.total == BULK["total"]
    assert page.next_cursor == BULK["token"]
    assert "limit" not in last_request(httpx_mock).url.params
    assert last_params(httpx_mock)["sort"] == "publicationDate:asc"

    httpx_mock.add_response(json=load_fixture("bulk_next.json"))
    second = await client.papers.bulk_search(query="crispr", token=page.next_cursor)
    assert second.results
    assert last_params(httpx_mock)["token"] == BULK["token"]


async def test_bulk_search_takes_filters_positionally(client, httpx_mock):
    httpx_mock.add_response(json=BULK)
    await client.papers.bulk_search(
        PaperSearchFilters(year="2020-2023"), query="crispr"
    )
    assert last_params(httpx_mock)["year"] == "2020-2023"


async def test_bulk_search_rejects_a_filter_model_as_query(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="filter model as query"):
        await client.papers.bulk_search(
            query=cast(Any, PaperSearchFilters(year="2020"))
        )
    assert not httpx_mock.get_requests()


async def test_bulk_iterate_follows_token(client, httpx_mock):
    httpx_mock.add_response(json=BULK)
    httpx_mock.add_response(json=load_fixture("bulk_next.json"))
    records = [
        record async for record in client.papers.bulk_iterate(query="crispr", limit=3)
    ]
    assert len(records) == 3
    assert [r.url.params.get("token") for r in httpx_mock.get_requests()] == [
        None,
        BULK["token"],
    ]


async def test_bulk_iterate_limit_zero_sends_no_request(client, httpx_mock):
    records = [
        record async for record in client.papers.bulk_iterate(query="crispr", limit=0)
    ]
    assert records == []
    assert not httpx_mock.get_requests()


def test_bulk_iterate_rejects_negative_limit(client):
    with pytest.raises(ConfigurationError, match="non-negative"):
        client.papers.bulk_iterate(query="crispr", limit=-1)


async def test_bulk_iterate_stops_on_a_repeated_token(client, httpx_mock):
    """A continuation token answered twice would loop forever; the client raises."""
    body = {"total": 2, "token": "same", "data": [paper("p1")]}
    httpx_mock.add_response(json=body)
    httpx_mock.add_response(json=body)

    async def drain() -> list:
        return [record async for record in client.papers.bulk_iterate(query="crispr")]

    with pytest.raises(APIError, match="same continuation token") as exc_info:
        await drain()
    assert exc_info.value.response is not None
    assert len(httpx_mock.get_requests()) == 2


async def test_iterate_defaults_to_the_bulk_token_route(client, httpx_mock):
    """A harvest follows the bulk tokens; /paper/search has a 10,000 window."""
    httpx_mock.add_response(json=BULK)
    httpx_mock.add_response(json={"total": 4, "token": None, "data": [paper("p3")]})
    records = [
        record async for record in client.papers.iterate(query="crispr", limit=3)
    ]
    assert len(records) == 3
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == ["/graph/v1/paper/search/bulk", "/graph/v1/paper/search/bulk"]


async def test_iterate_resumes_from_a_saved_bulk_cursor(client, httpx_mock):
    httpx_mock.add_response(json={"total": 4, "token": None, "data": [paper("p9")]})
    records = [
        record async for record in client.papers.iterate(query="crispr", cursor="TOK")
    ]
    assert last_params(httpx_mock)["token"] == "TOK"
    assert records


async def test_iterate_via_search_pages_offsets(client, httpx_mock):
    body = {
        "total": 2,
        "offset": 0,
        "next": None,
        "data": [paper("p1"), paper("p2")],
    }
    httpx_mock.add_response(json=body)
    records = [
        record
        async for record in client.papers.iterate(query="x", via="search", limit=5)
    ]
    assert len(records) == 2
    request = last_request(httpx_mock)
    assert request.url.path == "/graph/v1/paper/search"
    assert "token" not in request.url.params


def test_iterate_rejects_bad_via_and_bulk_page_size(client):
    with pytest.raises(ConfigurationError, match='via must be "bulk" or "search"'):
        client.papers.iterate(query="x", via="offset")
    with pytest.raises(ConfigurationError, match="takes no page_size"):
        client.papers.iterate(query="x", page_size=5)


async def test_collect_defaults_to_bulk_and_first_stays_relevance_ordered(
    client, httpx_mock
):
    httpx_mock.add_response(json=BULK)
    httpx_mock.add_response(json={"total": 4, "token": None, "data": [paper("p3")]})
    collected = await client.papers.collect(query="crispr", limit=3)
    assert len(collected) == 3
    assert httpx_mock.get_requests()[0].url.path == "/graph/v1/paper/search/bulk"

    httpx_mock.add_response(json=search_envelope([paper("top")]))
    top = await client.papers.first(query="nanometer scale thermometry")
    assert top is not None
    assert last_request(httpx_mock).url.path == "/graph/v1/paper/search"
    assert last_params(httpx_mock)["limit"] == "1"


async def test_first_rejects_a_cursor(client):
    with pytest.raises(ConfigurationError, match="takes no cursor"):
        await client.papers.first(query="x", cursor="TOK")


async def test_batch_get_keys_by_every_external_id_form(client, httpx_mock):
    """A DOI-keyed batch keys each record under the ids it was asked for.

    Recorded live answer (2026-12-15) for a ``/paper/batch`` call keyed by
    DOIs and an arXiv id; the records carry ``paperId`` only, which the
    pre-#28 keying discarded wholesale.
    """
    records = load_fixture("paper_batch_by_doi.json")
    httpx_mock.add_response(json=records)
    results = await client.papers.batch_get(
        [
            "DOI:10.1038/nature12373",
            "DOI:10.1145/3292500.3330919",
            "ARXIV:2101.00111",
        ]
    )
    assert set(results) == {
        "DOI:10.1038/nature12373",
        "DOI:10.1145/3292500.3330919",
        "ARXIV:2101.00111",
    }
    assert results["DOI:10.1038/nature12373"].external_ids.pubmed == "23903748"


async def test_batch_get_matches_dois_case_insensitively(client, httpx_mock):
    httpx_mock.add_response(
        json=[paper("p1", externalIds={"DOI": "10.1038/Nature12373"})]
    )
    results = await client.papers.batch_get(["DOI:10.1038/nature12373"])
    assert set(results) == {"DOI:10.1038/nature12373"}


async def test_batch_get_keys_by_corpus_id_and_mag(client, httpx_mock):
    httpx_mock.add_response(
        json=[paper("p1", externalIds={"CorpusId": 4314121, "MAG": "2159974629"})]
    )
    results = await client.papers.batch_get(["CorpusId:4314121", "MAG:2159974629"])
    assert set(results) == {"CorpusId:4314121", "MAG:2159974629"}


async def test_batch_get_posts_ids_and_drops_nulls(client, httpx_mock):
    httpx_mock.add_response(json=[paper("ARXIV:2106.15928"), None, None])
    results = await client.papers.batch_get(
        ["ARXIV:2106.15928", "DOI:10.9999/nope", "DOI:10.9999/also-nope"],
        select=["title", "year"],
    )
    request = last_request(httpx_mock)
    assert request.method == "POST"
    assert request.url.path == "/graph/v1/paper/batch"
    assert request.url.params["fields"] == "title,year"
    assert json.loads(request.read()) == {
        "ids": ["ARXIV:2106.15928", "DOI:10.9999/nope", "DOI:10.9999/also-nope"]
    }
    assert set(results) == {"ARXIV:2106.15928"}
    assert results["ARXIV:2106.15928"].title


async def test_batch_get_empty_ids_sends_nothing(client, httpx_mock):
    assert await client.papers.batch_get([]) == {}
    assert not httpx_mock.get_requests()


async def test_batch_get_rejects_blank_ids(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.papers.batch_get(["DOI:10.1038/nature12373", "   "])
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.authors.batch_get([" "])
    assert not httpx_mock.get_requests()


async def test_batch_get_deduplicates_ids(client, httpx_mock):
    httpx_mock.add_response(json=[paper("ARXIV:2106.15928")])
    results = await client.papers.batch_get(["ARXIV:2106.15928", "ARXIV:2106.15928"])
    assert json.loads(last_request(httpx_mock).read()) == {"ids": ["ARXIV:2106.15928"]}
    assert set(results) == {"ARXIV:2106.15928"}


async def test_paper_batch_get_chunks_past_500_ids(client, httpx_mock):
    ids = [f"CorpusId:{n}" for n in range(501)]
    # Chunks run concurrently, so the order of the requests is not fixed
    # and every answer carries every paper.
    for _ in range(2):
        httpx_mock.add_response(json=[paper(value) for value in ids])
    results = await client.papers.batch_get(ids)
    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert all(request.url.path == "/graph/v1/paper/batch" for request in requests)
    assert sorted(
        (json.loads(request.read())["ids"] for request in requests), key=len
    ) == [ids[500:], ids[:500]]
    assert len(results) == 501


async def test_author_batch_get_chunks_past_1000_ids(client, httpx_mock):
    ids = [str(n) for n in range(1001)]
    # Chunks run concurrently, so the order of the requests is not fixed
    # and every answer carries every author.
    for _ in range(2):
        httpx_mock.add_response(json=[author(value) for value in ids])
    results = await client.authors.batch_get(ids)
    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert all(request.url.path == "/graph/v1/author/batch" for request in requests)
    assert sorted(
        (json.loads(request.read())["ids"] for request in requests), key=len
    ) == [ids[1000:], ids[:1000]]
    assert len(results) == 1001


async def test_paper_batch_get_caps_chunks_at_400_with_the_embedding(
    client, httpx_mock
):
    ids = [f"CorpusId:{n}" for n in range(801)]
    # Chunks run concurrently, so the order of the requests is not fixed
    # and every answer carries every paper.
    for _ in range(3):
        httpx_mock.add_response(json=[paper(value) for value in ids])
    results = await client.papers.batch_get(
        ids, select=["title", "embedding.specter_v2"]
    )
    requests = httpx_mock.get_requests()
    assert sorted(len(json.loads(request.read())["ids"]) for request in requests) == [
        1,
        400,
        400,
    ]
    assert all(
        request.url.params["fields"] == "title,embedding.specter_v2"
        for request in requests
    )
    assert len(results) == 801


async def test_paper_batch_get_halves_a_chunk_the_route_refuses_for_its_size(
    client, httpx_mock
):
    ids = [f"CorpusId:{n}" for n in range(4)]
    httpx_mock.add_response(status_code=413, json={"message": "Payload Too Large"})
    httpx_mock.add_response(json=[paper("CorpusId:0"), paper("CorpusId:1")])
    httpx_mock.add_response(
        status_code=400, json={"message": "Response size exceeds the 10 MB cap"}
    )
    httpx_mock.add_response(json=[paper("CorpusId:2")])
    httpx_mock.add_response(json=[paper("CorpusId:3")])
    results = await client.papers.batch_get(ids, select=["embedding.specter_v2"])
    assert [
        json.loads(request.read())["ids"] for request in httpx_mock.get_requests()
    ] == [
        ids,
        ids[:2],
        ids[2:],
        ids[2:3],
        ids[3:],
    ]
    assert set(results) == set(ids)


async def test_paper_batch_get_raises_when_a_single_id_is_still_refused(
    client, httpx_mock
):
    for _ in range(2):
        httpx_mock.add_response(status_code=413)
    with pytest.raises(APIError) as exc_info:
        await client.papers.batch_get(["CorpusId:1", "CorpusId:2"])
    assert exc_info.value.response is not None
    assert exc_info.value.response.status_code == 413
    assert len(httpx_mock.get_requests()) == 2


async def test_paper_batch_get_returns_nothing_when_every_id_is_unknown(
    client, httpx_mock, caplog
):
    httpx_mock.add_response(
        status_code=400, json={"message": "no valid paper ids given"}
    )
    httpx_mock.add_response(json=[paper("ARXIV:2106.15928")])
    with caplog.at_level(logging.DEBUG):
        results = await client.papers.batch_get(
            ["DOI:10.9999/nope", "DOI:10.9999/also-nope", "ARXIV:2106.15928"],
            batch_size=2,
            concurrency=1,
        )
    assert set(results) == {"ARXIV:2106.15928"}
    assert "every id of a 2-id chunk is unknown" in caplog.text

    # A 400 for any other reason still raises.
    httpx_mock.add_response(status_code=400, json={"message": "Bad request"})
    with pytest.raises(APIError) as exc_info:
        await client.papers.batch_get(["DOI:10.9999/nope"])
    assert exc_info.value.response is not None
    assert exc_info.value.response.status_code == 400


async def test_author_aliases_field_raises_before_any_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="aliases"):
        await client.authors.get("1741101", select=["name", "aliases"])
    with pytest.raises(ConfigurationError, match="aliases"):
        await client.authors.search(query="adam smith", select=["aliases"])
    with pytest.raises(ConfigurationError, match="aliases"):
        await client.authors.batch_get(["1741101"], params={"fields": "name,aliases"})
    assert not httpx_mock.get_requests()


async def test_batch_get_wrong_envelope_raises_api_error(client, httpx_mock):
    httpx_mock.add_response(json={"unexpected": "envelope"})
    with pytest.raises(APIError, match="without a record list") as exc_info:
        await client.papers.batch_get(["DOI:10.1038/nature12373"])
    assert exc_info.value.response is not None
    assert exc_info.value.response.status_code == 200


async def test_batch_get_wraps_an_invalid_record_in_validation_error(
    client, httpx_mock
):
    httpx_mock.add_response(json=[{"paperId": {"deep": {"id": 1}}}])
    with pytest.raises(ValidationError) as exc_info:
        await client.papers.batch_get(["DOI:10.1038/nature12373"])
    assert exc_info.value.response is not None
    assert exc_info.value.response.status_code == 200


async def test_batch_get_passes_params_through(client, httpx_mock):
    httpx_mock.add_response(json=[paper("ARXIV:2106.15928")])
    await client.papers.batch_get(
        ["ARXIV:2106.15928"], params={"citationDetails": "context"}
    )
    assert last_params(httpx_mock)["citationDetails"] == "context"


async def test_citations_and_references(client, httpx_mock):
    httpx_mock.add_response(json=CITATIONS)
    citations = await client.papers.citations(
        "DOI:10.1038/nature12373",
        select=["title", "contexts", "isInfluential"],
        page_size=2,
        offset=5,
    )
    assert last_request(httpx_mock).url.raw_path.split(b"?")[0] == (
        b"/graph/v1/paper/DOI%3A10.1038%2Fnature12373/citations"
    )
    assert last_params(httpx_mock) == {
        "fields": "title,contexts,isInfluential",
        "limit": "2",
        "offset": "5",
    }
    assert citations.results[0].citing_paper is not None
    assert citations.next_cursor == str(CITATIONS["next"])

    httpx_mock.add_response(json=load_fixture("references.json"))
    references = await client.papers.references("DOI:10.1038/nature12373")
    assert last_request(httpx_mock).url.path.endswith("/references")
    assert references.results[0].cited_paper is not None


async def test_paper_authors_page(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("paper_authors.json"))
    authors = await client.papers.authors("DOI:10.1038/nature12373", page_size=3)
    assert authors.results[0].name
    assert authors.next_cursor == "5"


async def test_autocomplete_reads_matches(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("autocomplete.json"))
    candidates = await client.papers.autocomplete("semanti")
    assert last_request(httpx_mock).url.path == "/graph/v1/paper/autocomplete"
    assert candidates
    assert candidates[0].title


async def test_autocomplete_rejects_blank(client):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.papers.autocomplete("  ")


async def test_search_match_returns_first_candidate(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("paper_match.json"))
    match = await client.papers.search_match("nanometer scale thermometry")
    assert last_request(httpx_mock).url.path == "/graph/v1/paper/search/match"
    assert match.paper is not None
    assert match.paper.paper_id == "a5de30adc5c22bc86e8cfabe7fbd07c052d196a8"
    assert match.match_score == 260.92


async def test_search_match_raises_when_no_candidate(client, httpx_mock):
    httpx_mock.add_response(json={"data": []})
    with pytest.raises(NotFoundError):
        await client.papers.search_match("zzz no such title zzz")


async def test_author_get_search_papers_and_batch_get(client, httpx_mock):
    httpx_mock.add_response(json=AUTHOR)
    record = await client.authors.get("1741101")
    assert record.name == "Oren Etzioni"

    httpx_mock.add_response(json=AUTHOR_SEARCH)
    page = await client.authors.search(query="adam smith", page_size=5)
    assert page.total == AUTHOR_SEARCH["total"]
    assert last_request(httpx_mock).url.path == "/graph/v1/author/search"

    httpx_mock.add_response(json=AUTHOR_SEARCH)
    await client.authors.search(query="adam smith", select=["name", "hIndex"])
    assert last_params(httpx_mock)["fields"] == "name,hIndex"

    httpx_mock.add_response(json=list_envelope([paper("1")]))
    papers = await client.authors.papers("1741101", select=["title"])
    assert last_request(httpx_mock).url.path == "/graph/v1/author/1741101/papers"
    assert papers.results[0].paper_id == "1"

    httpx_mock.add_response(json=[author("1741101"), None])
    authors = await client.authors.batch_get(["1741101", "99999999"])
    assert set(authors) == {"1741101"}
    request = last_request(httpx_mock)
    assert request.url.path == "/graph/v1/author/batch"
    assert "fields" not in request.url.params


async def test_recommendations_for_paper_and_for_list(client, httpx_mock):
    httpx_mock.add_response(json=REC)
    papers = await client.recommendations.for_paper(
        "DOI:10.1038/nature12373", select=["title"], page_size=5
    )
    request = last_request(httpx_mock)
    assert request.url.host == "api.semanticscholar.org"
    assert request.url.path == (
        "/recommendations/v1/papers/forpaper/DOI:10.1038/nature12373"
    )
    assert papers

    httpx_mock.add_response(json=load_fixture("rec_forlist.json"))
    listed = await client.recommendations.for_list(
        ["ARXIV:2106.15928"],
        ["DOI:10.1038/nature12373"],
        select=["title"],
    )
    request = last_request(httpx_mock)
    assert request.method == "POST"
    assert request.url.path == "/recommendations/v1/papers/"
    assert json.loads(request.read()) == {
        "positivePaperIds": ["ARXIV:2106.15928"],
        "negativePaperIds": ["DOI:10.1038/nature12373"],
    }
    assert listed


async def test_recommendations_normalize_site_url_ids(client, httpx_mock):
    httpx_mock.add_response(json=REC)
    papers = await client.recommendations.for_paper(
        "https://www.semanticscholar.org/paper/a-slug/abc123"
    )
    assert last_request(httpx_mock).url.path == (
        "/recommendations/v1/papers/forpaper/abc123"
    )
    assert papers

    httpx_mock.add_response(json=load_fixture("rec_forlist.json"))
    await client.recommendations.for_list(
        ["https://semanticscholar.org/paper/another/def456"],
        ["ARXIV:2106.15928"],
    )
    assert json.loads(last_request(httpx_mock).read()) == {
        "positivePaperIds": ["def456"],
        "negativePaperIds": ["ARXIV:2106.15928"],
    }


async def test_recommendations_for_list_rejects_empty_lists(client):
    with pytest.raises(ConfigurationError, match="positive or negative"):
        await client.recommendations.for_list([])


async def test_recommendations_wrong_envelope_raises_api_error(client, httpx_mock):
    """A body without ``recommendedPapers`` is an upstream fault, not []."""
    httpx_mock.add_response(json={"error": "service unavailable"})
    with pytest.raises(APIError, match="recommendedPapers") as exc_info:
        await client.recommendations.for_paper("DOI:10.1038/nature12373")
    assert exc_info.value.response is not None
    assert exc_info.value.response.status_code == 200


async def test_datasets_releases_and_release(client, httpx_mock):
    httpx_mock.add_response(json=RELEASES)
    releases = await client.datasets.releases()
    assert releases[0] == "2022-05-10"

    httpx_mock.add_response(json=RELEASE)
    release = await client.datasets.release("latest")
    assert release.release_id == "2026-11-24"
    assert release.datasets
    assert release.datasets[0].name == "abstracts"


async def test_datasets_has_no_latest(client):
    assert not hasattr(client.datasets, "latest")


async def test_datasets_releases_wrong_envelope_raises_api_error(client, httpx_mock):
    httpx_mock.add_response(json={"releases": []})
    with pytest.raises(APIError, match="without a list") as exc_info:
        await client.datasets.releases()
    assert exc_info.value.response is not None
    assert exc_info.value.response.status_code == 200


async def test_datasets_dataset_and_diffs(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("dataset_metadata.json"))
    dataset = await client.datasets.dataset("abstracts")
    assert last_request(httpx_mock).url.path == (
        "/datasets/v1/release/latest/dataset/abstracts"
    )
    assert dataset.files

    httpx_mock.add_response(json=load_fixture("dataset_diffs.json"))
    diffs = await client.datasets.diffs("abstracts", "2026-11-17", "2026-11-24")
    assert last_request(httpx_mock).url.path == (
        "/datasets/v1/diffs/2026-11-17/to/2026-11-24/abstracts"
    )
    assert diffs.diffs[0].update_files


async def test_snippets_and_patents(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("snippets.json"))
    result = await client.snippets.search("protein folding", page_size=1)
    assert result.data[0].score is not None

    httpx_mock.add_response(json=load_fixture("patent.json"))
    patent_record = await client.patents.get("US10296086B2")
    assert last_request(httpx_mock).url.path == "/graph/v1/patent/US10296086B2"
    assert patent_record.title

    httpx_mock.add_response(json=search_envelope([{"ucid": "US1"}], total=1))
    patents = await client.patents.search(
        query="neural network", select=["title"], page_size=5
    )
    assert last_request(httpx_mock).url.path == "/graph/v1/patent/search"
    assert patents.results[0].ucid == "US1"

    httpx_mock.add_response(json=list_envelope([{"ucid": "US11532318B2"}], total=1))
    citations = await client.patents.outbound_citations(
        "CorpusId:4314121", select=["title"], page_size=5, offset=0
    )
    request = last_request(httpx_mock)
    assert request.url.raw_path.split(b"?")[0] == (
        b"/graph/v1/patent/outbound-citations/CorpusId%3A4314121"
    )
    assert dict(request.url.params) == {
        "fields": "title",
        "limit": "5",
        "offset": "0",
    }
    assert isinstance(citations.total, int)
    assert citations.results[0].ucid == "US11532318B2"


async def test_patent_batch_get_is_disabled(client):
    """The API has no patent batch route, so ``batch_get`` refuses early."""
    with pytest.raises(ConfigurationError, match="batch_get is disabled"):
        await client.patents.batch_get(["US10296086B2"])


async def test_patent_outbound_citations_meta_keeps_the_offset_state(
    client, httpx_mock
):
    """``Page.meta`` carries the envelope's ``total``, ``offset``, and ``next``."""
    httpx_mock.add_response(
        json={"data": [{"ucid": "US1"}], "total": 9, "offset": 0, "next": 5}
    )
    page = await client.patents.outbound_citations("CorpusId:4314121")
    assert page.total == 9
    assert page.next_cursor == "5"
    assert page.meta["offset"] == 0


async def test_patent_outbound_citations_unwraps_a_site_url(client, httpx_mock):
    httpx_mock.add_response(json=list_envelope([{"ucid": "US1"}], total=1))
    await client.patents.outbound_citations(
        "https://www.semanticscholar.org/paper/a-slug/abc123"
    )
    assert last_request(httpx_mock).url.raw_path.split(b"?")[0] == (
        b"/graph/v1/patent/outbound-citations/abc123"
    )


async def test_base_url_override_points_elsewhere(httpx_mock, settings):
    httpx_mock.add_response(json=PAPER)
    client = SemanticScholarClient(
        settings=settings, base_url="https://s2.example/graph/v1/"
    )
    async with client:
        await client.papers.get("DOI:10.1038/nature12373")
    assert (
        last_request(httpx_mock).url.path == "/graph/v1/paper/DOI:10.1038/nature12373"
    )


async def test_base_url_args_reach_the_datasets_and_recommendations_apis(
    httpx_mock, settings
):
    """One constructor override points both side APIs at the mock host."""
    httpx_mock.add_response(json=RELEASE)
    httpx_mock.add_response(json=REC)
    client = SemanticScholarClient(
        settings=settings,
        datasets_base_url="https://mock.example/datasets/v1",
        recommendations_base_url="https://mock.example/recommendations/v1",
    )
    async with client:
        release = await client.datasets.release("latest")
        papers = await client.recommendations.for_paper("DOI:10.1038/nature12373")
    paths = [request.url.path for request in httpx_mock.get_requests()]
    assert paths[0] == "/datasets/v1/release/latest"
    assert paths[1] == "/recommendations/v1/papers/forpaper/DOI:10.1038/nature12373"
    assert release.release_id is not None
    assert papers


async def test_sub_list_routes_encode_the_id(client, httpx_mock):
    """Every route encodes the id as one path segment, as ``get()`` does."""
    httpx_mock.add_response(json=list_envelope([{"citingPaper": PAPER}]))
    await client.papers.citations("URL:https://example.org/a b?x=1")
    assert last_request(httpx_mock).url.raw_path == (
        b"/graph/v1/paper/URL%3Ahttps%3A%2F%2Fexample.org%2Fa%20b%3Fx%3D1/citations"
    )


async def test_blank_ids_are_rejected_before_a_request(client, httpx_mock):
    calls = [
        lambda: client.papers.citations(" "),
        lambda: client.papers.references(""),
        lambda: client.papers.authors("  "),
        lambda: client.authors.papers(" "),
        lambda: client.patents.get(""),
        lambda: client.patents.outbound_citations("  "),
        lambda: client.datasets.release(" "),
        lambda: client.datasets.dataset("papers", release_id=""),
        lambda: client.recommendations.for_paper(" "),
    ]
    for call in calls:
        with pytest.raises(ConfigurationError, match="non-empty"):
            await call()
    assert not httpx_mock.get_requests()


async def test_inactive_api_key_raises_auth_error(httpx_mock):
    """A rejected key is an error and never a silent fall back to no key."""
    settings = SemanticScholarSettings(
        _env_file=None,
        api_key="inactive-key",
        max_requests_per_second=1_000_000.0,
        max_retries=0,
        timeout=5.0,
    )
    httpx_mock.add_response(json={"message": "Forbidden"}, status_code=403)
    async with SemanticScholarClient(settings=settings) as keyed:
        get = partial(keyed.papers.get, "DOI:10.1038/nature12373")
        with pytest.raises(AuthError, match="403"):
            await get()
    requests = httpx_mock.get_requests()
    assert len(requests) == 1
    assert requests[0].headers["x-api-key"] == "inactive-key"


async def test_references_keep_the_source_paper_in_meta(client, httpx_mock):
    """The references envelope carries the source paper beside the list."""
    httpx_mock.add_response(
        json={
            "offset": 0,
            "next": 2,
            "citingPaperInfo": {"title": "Nanometer scale thermometry"},
            "data": [{"citedPaper": PAPER}],
        }
    )
    page = await client.papers.references("DOI:10.1038/nature12373")
    assert page.next_cursor == "2"
    assert page.meta["citingPaperInfo"]["title"] == "Nanometer scale thermometry"
    assert page.results[0].cited_paper is not None


async def test_bulk_search_last_page_has_no_token(client, httpx_mock):
    """The last page carries ``token`` as ``null``, not as a string."""
    httpx_mock.add_response(json={"total": 1, "token": None, "data": [PAPER]})
    page = await client.papers.bulk_search(query="crispr")
    assert page.total == 1
    assert page.next_cursor is None


async def test_citations_pass_extra_params(client, httpx_mock):
    httpx_mock.add_response(json=CITATIONS)
    await client.papers.citations(
        "DOI:10.1038/nature12373",
        select=["title"],
        params={"publicationDateOrYear": "2020:2021"},
    )
    assert last_params(httpx_mock)["publicationDateOrYear"] == "2020:2021"


async def test_references_and_authors_pass_extra_params(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("references.json"))
    await client.papers.references(
        "DOI:10.1038/nature12373",
        select=["title"],
        params={"publicationDateOrYear": "2020:2021"},
    )
    assert last_params(httpx_mock)["publicationDateOrYear"] == "2020:2021"

    httpx_mock.add_response(json=load_fixture("paper_authors.json"))
    await client.papers.authors(
        "DOI:10.1038/nature12373", select=["name"], params={"foo": "bar"}
    )
    assert last_params(httpx_mock)["foo"] == "bar"


def test_search_match_validates_match_score():
    with pytest.raises(ValidationError, match="matchScore"):
        PaperMatch.from_record({"paperId": "abc123", "matchScore": "high"})


async def test_search_match_passes_filters(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("paper_match.json"))
    match = await client.papers.search_match(
        "nanometer scale thermometry", filters=PaperSearchFilters(year="2013")
    )
    assert match.paper is not None
    assert last_request(httpx_mock).url.path == "/graph/v1/paper/search/match"
    assert last_params(httpx_mock)["year"] == "2013"


async def test_author_papers_pass_extra_params(client, httpx_mock):
    httpx_mock.add_response(
        json=list_envelope([paper("a5de30adc5c22bc86e8cfabe7fbd07c052d196a8")])
    )
    await client.authors.papers(
        "1741101",
        select=["title"],
        params={"publicationDateOrYear": "2013"},
    )
    assert last_params(httpx_mock)["publicationDateOrYear"] == "2013"


async def test_recommendations_for_paper_passes_params(client, httpx_mock):
    httpx_mock.add_response(json=REC)
    await client.recommendations.for_paper(
        "DOI:10.1038/nature12373", params={"from": "all-cs"}, page_size=3
    )
    assert last_params(httpx_mock) == {"from": "all-cs", "limit": "3"}


async def test_snippet_search_passes_params(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("snippets.json"))
    await client.snippets.search(
        "protein folding", page_size=2, params={"year": "2020-2021"}
    )
    assert last_request(httpx_mock).url.path == "/graph/v1/snippet/search"
    assert last_params(httpx_mock) == {
        "query": "protein folding",
        "limit": "2",
        "year": "2020-2021",
    }


@pytest.mark.parametrize(
    ("resource", "kwargs"),
    [
        pytest.param("snippets", {"query": "  "}, id="snippets-blank"),
        pytest.param("patents", {"query": " "}, id="patents-blank"),
        pytest.param("patents", {}, id="patents-missing"),
    ],
)
async def test_search_routes_reject_blank_or_missing_queries(
    client, httpx_mock, resource, kwargs
):
    search = getattr(client, resource).search
    with pytest.raises(ConfigurationError, match="non-empty"):
        await search(**kwargs)
    assert not httpx_mock.get_requests()


async def test_author_search_page_size_is_capped_at_1000(client, httpx_mock):
    """Author search takes 1000 records a page where paper search takes 100."""
    httpx_mock.add_response(json=AUTHOR_SEARCH)
    await client.authors.search(query="adam smith", page=2, page_size=1000)
    assert last_params(httpx_mock)["limit"] == "1000"
    assert last_params(httpx_mock)["offset"] == "1000"

    httpx_mock.add_response(json=PAGE)
    await client.papers.search(query="x", page_size=1000)
    assert last_params(httpx_mock)["limit"] == "100"


async def test_patent_search_sends_query_pagesize_and_offset(client, httpx_mock):
    httpx_mock.add_response(json=search_envelope([{"ucid": "US1"}]))
    page = await client.patents.search(
        query="neural network", select=["title"], page_size=5, page=3
    )
    assert last_params(httpx_mock) == {
        "query": "neural network",
        "fields": "title",
        "limit": "5",
        "offset": "10",
    }
    assert page.total == 1
    assert page.next_cursor == "1"
