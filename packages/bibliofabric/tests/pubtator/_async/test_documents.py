"""Request shape and response parsing of the documents resource (mocked)."""

import pytest

from bibliofabric import ConfigurationError, ValidationError

from ..conftest import search_envelope, search_hit


async def test_search_sends_text_and_page(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([search_hit()]))

    page = await client.documents.search(query="@CHEMICAL_remdesivir", page=2)

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/research/pubtator3-api/search/"
    assert request.url.params["text"] == "@CHEMICAL_remdesivir"
    assert request.url.params["page"] == "2"
    assert "page_size" not in request.url.params
    assert page.total == 1
    assert page.results[0].pmid == 36092303
    assert page.results[0].title.startswith("In Alzheimer-prone")


async def test_search_meta_carries_facets_and_totals(httpx_mock, client):
    envelope = search_envelope(
        [search_hit()],
        count=23295,
        total_pages=2330,
        facets={
            "facet_queries": {},
            "facet_fields": {
                "journal": [{"name": "Cureus", "type": "int", "value": 616}]
            },
        },
    )
    httpx_mock.add_response(json=envelope)

    page = await client.documents.search(query="remdesivir")

    assert page.meta["total_pages"] == 2330
    assert page.meta["facets"]["facet_fields"]["journal"][0]["name"] == "Cureus"


async def test_search_rejects_page_size(httpx_mock, client):
    with pytest.raises(ConfigurationError, match="does not support page_size"):
        await client.documents.search(query="x", page_size=5)


async def test_search_rejects_sort_and_select(httpx_mock, client):
    with pytest.raises(ConfigurationError, match="does not support sorting"):
        await client.documents.search(query="x", sort="date")
    with pytest.raises(ConfigurationError, match="does not support field"):
        await client.documents.search(query="x", select=["title"])


async def test_search_get_and_exists_unsupported(client):
    with pytest.raises(ConfigurationError, match="does not support get()"):
        await client.documents.get("36092303")
    with pytest.raises(ConfigurationError, match="does not support exists()"):
        await client.documents.exists("36092303")


async def test_first_returns_none_without_hits(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([]))

    assert await client.documents.first(query="zzzqqq") is None


async def test_count_reads_the_hit_count(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([search_hit()], count=23295))

    assert await client.documents.count(query="remdesivir") == 23295


async def test_iterate_walks_pages(httpx_mock, client):
    hits = [search_hit(str(1000 + n)) for n in range(10)]
    httpx_mock.add_response(json=search_envelope(hits, count=12, current=1))
    httpx_mock.add_response(
        json=search_envelope(hits[:2], count=12, current=2, total_pages=2)
    )

    collected = [
        record async for record in client.documents.iterate(query="x", limit=15)
    ]

    assert [record.pmid for record in collected] == [1000 + n for n in range(10)] + [
        1000,
        1001,
    ]
    second = httpx_mock.get_requests()[1]
    assert second.url.params["page"] == "2"


async def test_validation_error_carries_payload(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([{"_id": "1", "pmid": "x"}]))

    with pytest.raises(ValidationError):
        await client.documents.search(query="x")


async def test_malformed_envelope_is_not_an_empty_page(httpx_mock, client):
    httpx_mock.add_response(json={"detail": "throttled"})

    with pytest.raises(Exception, match="search envelope"):
        await client.documents.search(query="x")
