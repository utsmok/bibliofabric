"""Outgoing request shape: paths, query-in-path, paging, identifier lookups."""

import logging

import pytest

from bibliofabric import ConfigurationError, NotFoundError, ValidationError

from ..conftest import envelope, journal, load_fixture

JOURNAL_PAGE = load_fixture("journal_by_issn.json")
ARTICLE_PAGE = load_fixture("article_by_doi.json")
EMPTY = load_fixture("empty_search.json")
JOURNAL_RECORD = load_fixture("journal_get_by_id.json")
ARTICLE_RECORD = load_fixture("article_get_by_id.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_path(httpx_mock) -> str:
    """The request path as it went out, with the percent-encoding kept."""
    return last_request(httpx_mock).url.raw_path.decode().split("?", 1)[0]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_search_encodes_the_query_in_the_path(client, httpx_mock):
    httpx_mock.add_response(json=JOURNAL_PAGE)
    page = await client.journals.search(query="title:plos one", page=3)
    assert page.total == JOURNAL_PAGE["total"]
    assert page.results[0].title == "PLoS ONE"
    request = last_request(httpx_mock)
    assert last_path(httpx_mock) == "/api/v4/search/journals/title%3Aplos%20one"
    assert request.headers["accept"] == "application/json"
    assert last_params(httpx_mock) == {"page": "3", "pageSize": "10"}


async def test_search_without_query_uses_match_all(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.journals.search()
    # ``quote`` leaves the sub-delim ``*`` as is; the colon test above shows
    # the encoding of the characters that need it.
    assert last_path(httpx_mock) == "/api/v4/search/journals/*"


async def test_search_clamps_page_size_to_50(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.journals.search(page_size=100)
    assert last_params(httpx_mock)["pageSize"] == "50"


async def test_search_forwards_sort(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.articles.search(query="title:hunger", sort="bibjson.year:desc")
    assert last_path(httpx_mock) == "/api/v4/search/articles/title%3Ahunger"
    assert last_params(httpx_mock) == {
        "page": "1",
        "pageSize": "10",
        "sort": "bibjson.year:desc",
    }


async def test_windows_past_1000_records_raise_without_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="first 1000 records"):
        await client.journals.search(page_size=50, page=21)
    with pytest.raises(ConfigurationError, match="first 1000 records"):
        await client.articles.search(page_size=1, page=1001)
    # A page size that does not divide 1000: page 143 starts at record 994,
    # so its window reaches record 1001.
    with pytest.raises(ConfigurationError, match="first 1000 records"):
        await client.articles.search(page_size=7, page=143)
    assert not httpx_mock.get_requests()


async def test_last_full_page_is_allowed(client, httpx_mock):
    httpx_mock.add_response(json=envelope([journal("a")]))
    await client.journals.search(page_size=50, page=20)
    assert last_params(httpx_mock) == {"page": "20", "pageSize": "50"}
    httpx_mock.add_response(json=envelope([journal("a")]))
    await client.articles.search(page_size=7, page=142)
    assert last_params(httpx_mock) == {"page": "142", "pageSize": "7"}


async def test_count_reads_total_with_one_record(client, httpx_mock):
    httpx_mock.add_response(json=JOURNAL_PAGE)
    assert await client.journals.count(query="issn:1932-6203") == JOURNAL_PAGE["total"]
    assert last_params(httpx_mock) == {"page": "1", "pageSize": "1"}


async def test_iterate_pages_until_total(client, httpx_mock):
    httpx_mock.add_response(json=envelope([journal("a"), journal("b")], total=3))
    httpx_mock.add_response(json=envelope([journal("c")], total=3))
    records = [record async for record in client.journals.iterate(query="*")]
    assert [record.id for record in records] == ["a", "b", "c"]
    assert [r.url.params["page"] for r in httpx_mock.get_requests()] == ["1", "2"]
    assert [r.url.params["pageSize"] for r in httpx_mock.get_requests()] == ["50", "50"]


async def test_iterate_limit_and_page_size(client, httpx_mock):
    httpx_mock.add_response(json=envelope([journal("a")], total=500))
    records = [record async for record in client.journals.iterate(query="*", limit=1)]
    assert len(records) == 1
    assert last_params(httpx_mock) == {"page": "1", "pageSize": "1"}


async def test_get_journal_by_issn(client, httpx_mock):
    httpx_mock.add_response(json=JOURNAL_PAGE)
    record = await client.journals.get("1932-6203")
    assert record.title == "PLoS ONE"
    assert last_path(httpx_mock) == "/api/v4/search/journals/issn%3A1932-6203"
    assert last_params(httpx_mock) == {"page": "1", "pageSize": "1"}


async def test_get_journal_accepts_compact_issn(client, httpx_mock):
    httpx_mock.add_response(json=JOURNAL_PAGE)
    await client.journals.get("19326203")
    assert last_path(httpx_mock) == "/api/v4/search/journals/issn%3A1932-6203"


async def test_get_journal_missing_issn_raises(client, httpx_mock):
    httpx_mock.add_response(json=EMPTY)
    with pytest.raises(NotFoundError, match="1234-5678"):
        await client.journals.get("1234-5678")


async def test_get_article_by_doi(client, httpx_mock):
    httpx_mock.add_response(json=ARTICLE_PAGE)
    record = await client.articles.get("https://doi.org/10.3389/fpubh.2020.00115")
    assert record.doi == "10.3389/fpubh.2020.00115"
    assert last_path(httpx_mock) == (
        "/api/v4/search/articles/doi%3A10.3389%2Ffpubh.2020.00115"
    )
    assert last_params(httpx_mock) == {"page": "1", "pageSize": "1"}


async def test_get_article_missing_doi_raises(client, httpx_mock):
    httpx_mock.add_response(json=EMPTY)
    with pytest.raises(NotFoundError, match="10.9999"):
        await client.articles.get("10.9999/nope")


async def test_exists_uses_the_search_route(client, httpx_mock):
    httpx_mock.add_response(json=JOURNAL_PAGE)
    assert await client.journals.exists("1932-6203") is True
    httpx_mock.add_response(json=EMPTY)
    assert await client.journals.exists("1234-5678") is False
    assert [r.method for r in httpx_mock.get_requests()] == ["GET", "GET"]


async def test_meta_carries_the_envelope_extras(client, httpx_mock):
    body = envelope([journal("a")], total=1)
    body["last"] = "https://doaj.org/api/v4/search/journals/*?page=1&pageSize=10"
    body["query"] = "*"
    httpx_mock.add_response(json=body)
    page = await client.journals.search()
    assert page.meta["query"] == "*"
    assert page.page == 1


async def test_bad_records_are_reported(client, httpx_mock):
    httpx_mock.add_response(json=envelope([{"id": "no-bibjson"}]))
    failures: list[ValidationError] = []
    records = [
        record
        async for record in client.journals.iterate(
            query="*", on_error="skip", failures=failures
        )
    ]
    assert records == []
    assert len(failures) == 1
    assert "bibjson" in str(failures[0])


async def test_get_journal_by_record_id(client, httpx_mock):
    httpx_mock.add_response(json=JOURNAL_RECORD)
    record = await client.journals.get(JOURNAL_RECORD["id"])
    assert record.title == "PLoS ONE"
    assert record.es_type == "journal"
    assert record.admin is not None and record.admin.in_doaj is True
    assert last_path(httpx_mock) == f"/api/v4/journals/{JOURNAL_RECORD['id']}"
    assert last_params(httpx_mock) == {}


async def test_get_article_by_record_id(client, httpx_mock):
    httpx_mock.add_response(json=ARTICLE_RECORD)
    record = await client.articles.get(ARTICLE_RECORD["id"])
    assert record.doi == "10.3389/fpubh.2020.00115"
    assert record.es_type == "article"
    assert record.admin is not None
    assert record.admin.in_doaj is True
    assert record.admin.publisher_record_id == "501082"
    assert last_path(httpx_mock) == f"/api/v4/articles/{ARTICLE_RECORD['id']}"


async def test_get_record_missing_record_raises(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json={"status": "not_found"})
    with pytest.raises(NotFoundError):
        await client.articles.get("0")


async def test_get_record_requires_an_id(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="non-empty id"):
        await client.journals.get("")
    with pytest.raises(ConfigurationError, match="non-empty id"):
        await client.articles.get("   ")
    assert not httpx_mock.get_requests()


async def test_search_rejects_a_blank_query(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="non-empty query"):
        await client.journals.search(query="   ")
    with pytest.raises(ConfigurationError, match="non-empty query"):
        await client.articles.count(query=" ")
    assert not httpx_mock.get_requests()


async def test_select_raises_because_doaj_has_no_field_selection(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="field selection"):
        await client.journals.get("1932-6203", select=["title"])
    with pytest.raises(ConfigurationError, match="field selection"):
        await client.articles.get("10.3389/fpubh.2020.00115", select=["title"])
    assert not httpx_mock.get_requests()


async def test_batch_get_is_disabled(client):
    with pytest.raises(ConfigurationError, match="batch"):
        await client.journals.batch_get(["1932-6203"])
    with pytest.raises(ConfigurationError, match="batch"):
        await client.articles.batch_get(["10.3389/fpubh.2020.00115"])


async def test_get_record_rejects_a_body_that_is_not_an_object(client, httpx_mock):
    httpx_mock.add_response(json=["not", "a", "record"])
    with pytest.raises(ValidationError, match="without a JSON object") as info:
        await client.journals.get("5714a995-9d9c-4d0e-8f7a-1")
    assert info.value.response is not None
    assert info.value.response.status_code == 200
    assert info.value.raw == ["not", "a", "record"]


async def test_search_raises_on_a_failed_record(client, httpx_mock):
    httpx_mock.add_response(json=envelope([{"id": "no-bibjson"}]))
    with pytest.raises(ValidationError, match="bibjson"):
        await client.journals.search(on_error="raise")


async def test_iterate_stops_cleanly_at_the_1000_record_cap(client, httpx_mock, caplog):
    for page_number in range(1, 21):
        records = [
            journal(f"id{(page_number - 1) * 50 + index:04d}") for index in range(50)
        ]
        httpx_mock.add_response(
            json=envelope(records, total=1500, page=page_number, page_size=50)
        )
    with caplog.at_level(logging.WARNING, logger="bibliofabric._async.resources"):
        records = [
            record async for record in client.journals.iterate(query="*", page_size=50)
        ]
    assert len(records) == 1000
    assert len(httpx_mock.get_requests()) == 20
    warning = caplog.records[0].message
    assert "1000-record offset cap" in warning
    assert "serving 1000 records" in warning


async def test_iterate_reraises_unrelated_configuration_errors(client, httpx_mock):
    httpx_mock.add_response(json=envelope([{"id": "no-bibjson"}]))
    with pytest.raises(ValidationError):
        _ = [record async for record in client.journals.iterate(query="*")]


async def test_iterate_limit_below_the_cap(client, httpx_mock):
    httpx_mock.add_response(
        json=envelope([journal("a"), journal("b")], total=1500, page_size=50)
    )
    records = [record async for record in client.journals.iterate(query="*", limit=2)]
    assert len(records) == 2
    assert len(httpx_mock.get_requests()) == 1
