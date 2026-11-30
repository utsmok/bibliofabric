"""Request shape and behavior of the documents resource (mocked)."""

import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError
from bibliofabric.hal import DocumentFilters

from ..conftest import document_record, error_envelope, search_envelope


async def test_search_sends_hal_params(httpx_mock, client):
    httpx_mock.add_response(
        json=search_envelope([document_record()], num_found=4_774_404)
    )

    page = await client.documents.search(query="microbiology", page_size=7)

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/search/"
    assert request.url.params["q"] == "microbiology"
    assert request.url.params["wt"] == "json"
    assert request.url.params["rows"] == "7"
    assert request.url.params["start"] == "0"
    assert "docid" in request.url.params["fl"]
    assert request.headers["Accept"] == "application/json"
    assert page.total == 4_774_404
    assert page.results[0].hal_id == "hal-03923934"


async def test_search_cursor_injects_default_sort(httpx_mock, client):
    httpx_mock.add_response(
        json=search_envelope([document_record()], next_cursor_mark="AoE=")
    )
    await client.documents.search(query="microbiology", cursor="AoE=")
    request = httpx_mock.get_requests()[0]
    assert request.url.params["cursorMark"] == "AoE="
    assert request.url.params["sort"] == "docid asc"
    assert "start" not in request.url.params


async def test_iterate_walks_cursor_pages(httpx_mock, client):
    httpx_mock.add_response(
        json=search_envelope([document_record("1")], next_cursor_mark="CUR2")
    )
    httpx_mock.add_response(
        json=search_envelope([document_record("2")], next_cursor_mark="CUR2")
    )

    records = [
        record async for record in client.documents.iterate(page_size=1, limit=2)
    ]

    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert requests[0].url.params["cursorMark"] == "*"
    assert requests[1].url.params["cursorMark"] == "CUR2"
    assert [record.docid for record in records] == ["1", "2"]


async def test_count_uses_zero_rows(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([], num_found=4_774_404))
    assert await client.documents.count(query="*:*") == 4_774_404
    assert httpx_mock.get_requests()[0].url.params["rows"] == "0"


async def test_document_filters_use_aliases(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([document_record()]))
    await client.documents.search(
        filters=DocumentFilters(doc_type=["ART", "COMM"], has_doi=True),
        page_size=1,
    )
    fq = httpx_mock.get_requests()[0].url.params["fq"]
    assert fq == 'docType_s:(ART OR COMM) AND doiId_s:["" TO *]'


def test_typed_filters_have_defaults():
    filters = DocumentFilters()
    assert filters.doc_type is None
    assert filters.keyword == []


async def test_get_by_hal_id(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([document_record()]))
    document = await client.documents.get("hal-03923934")
    request = httpx_mock.get_requests()[0]
    assert request.url.params["q"] == 'halId_s:"hal-03923934"'
    assert request.url.params["rows"] == "1"
    assert document.docid == "3923934"


async def test_get_by_doi_and_docid_and_url(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([document_record()]))
    httpx_mock.add_response(json=search_envelope([document_record()]))
    httpx_mock.add_response(json=search_envelope([document_record()]))
    await client.documents.get("10.1234/example")
    await client.documents.get("3923934")
    await client.documents.get("https://hal.science/hal-03923934v1")
    queries = [r.url.params["q"] for r in httpx_mock.get_requests()]
    assert queries == [
        'doiId_s:"10.1234/example"',
        "docid:3923934",
        'halId_s:"hal-03923934"',
    ]


async def test_get_rejects_free_text(httpx_mock, client):
    with pytest.raises(ConfigurationError):
        await client.documents.get("solar cells")


async def test_get_miss_raises_not_found(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([], num_found=0))
    with pytest.raises(NotFoundError):
        await client.documents.get("hal-00000000")


async def test_by_doi_returns_the_matching_records(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([document_record()], num_found=1))
    documents = await client.documents.by_doi("10.1234/example")
    assert httpx_mock.get_requests()[0].url.params["q"] == 'doiId_s:"10.1234/example"'
    assert documents[0].doi == "10.1234/example"


async def test_by_doi_rejects_other_text(httpx_mock, client):
    with pytest.raises(ConfigurationError):
        await client.documents.by_doi("not-a-doi")


async def test_exists_counts_the_query(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([], num_found=1))
    httpx_mock.add_response(json=search_envelope([], num_found=0))
    assert await client.documents.exists("hal-03923934") is True
    assert await client.documents.exists("hal-00000000") is False


async def test_batch_get_ors_the_ids(httpx_mock, client):
    httpx_mock.add_response(
        json=search_envelope([document_record("3923934"), document_record("564083")])
    )
    documents = await client.documents.batch_get(
        ["3923934", "564083"],
        field="docid",
        select=["docid"],
    )
    assert documents["3923934"].hal_id == "hal-03923934"
    request = httpx_mock.get_requests()[0]
    assert request.url.params["q"] == 'docid:("3923934" OR "564083")'
    assert request.url.params["rows"] == "2"
    assert sorted(documents) == ["3923934", "564083"]


async def test_batch_get_defaults_to_docid(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([document_record()]))
    documents = await client.documents.batch_get(["3923934"], select=["docid"])
    assert httpx_mock.get_requests()[0].url.params["q"] == 'docid:("3923934")'
    assert sorted(documents) == ["3923934"]


async def test_batch_get_field_serializes_the_model_alias(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([document_record()]))
    documents = await client.documents.batch_get(
        ["hal-03923934"], field="hal_id", select=["docid", "halId_s"]
    )
    assert httpx_mock.get_requests()[0].url.params["q"] == 'halId_s:("hal-03923934")'
    assert sorted(documents) == ["hal-03923934"]


async def test_error_envelope_raises_api_error(httpx_mock, client):
    httpx_mock.add_response(json=error_envelope())
    with pytest.raises(APIError):
        await client.documents.search(query="*:*", cursor="*")


async def test_scoped_paths(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([document_record()]))
    httpx_mock.add_response(json=search_envelope([document_record()]))
    await client.in_portal("tel").search(page_size=1)
    await client.in_collection("FRANCE-GRILLES").search(page_size=1)
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == ["/search/tel", "/search/FRANCE-GRILLES"]


async def test_meta_carries_facets(httpx_mock, client):
    httpx_mock.add_response(
        json=search_envelope(
            [],
            facet_counts={"facet_fields": {"docType_s": ["ART", 10]}},
        )
    )
    page = await client.documents.search(query="*", page_size=1)
    assert page.meta["facet_counts"]["facet_fields"]["docType_s"] == ["ART", 10]
