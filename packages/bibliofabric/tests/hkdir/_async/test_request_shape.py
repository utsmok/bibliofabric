"""Outgoing request shape: the DBH query body, bulk download, and stubs."""

import json

import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.hkdir import DbhFilter, DbhFilterSet

from ..conftest import journal_record

MATCH_ALL = [
    {
        "variabel": "Original tittel",
        "selection": {"filter": "all", "values": ["*"], "exclude": []},
    }
]


def last_body(httpx_mock) -> dict:
    return json.loads(httpx_mock.get_requests()[-1].read())


async def test_search_posts_the_default_match_all_body(client, httpx_mock):
    httpx_mock.add_response(json=[journal_record()])
    page = await client.journals.search()
    assert len(page.results) == 1
    request = httpx_mock.get_requests()[-1]
    assert request.method == "POST"
    assert request.url.raw_path.decode() == "/api/krtabeller/hentJSONTabellData"
    assert last_body(httpx_mock) == {
        "tabell_id": 851,
        "api_versjon": 1,
        "variabler": ["*"],
        "sortBy": [],
        "filter": MATCH_ALL,
    }


async def test_search_sends_the_id_filter_for_get(client, httpx_mock):
    httpx_mock.add_response(json=[journal_record()])
    journal = await client.journals.get("478900")
    assert journal.tidsskrift_id == "478900"
    assert last_body(httpx_mock)["filter"] == [
        {
            "variabel": "Tidsskrift id",
            "selection": {"filter": "item", "values": ["478900"], "exclude": []},
        }
    ]


async def test_search_forwards_a_filter_set(client, httpx_mock):
    httpx_mock.add_response(json=[])
    clause = DbhFilter(variabel="År", filter="item", values=["2024"])
    page = await client.publisher_levels.search(filters=DbhFilterSet([clause]))
    assert page.results == []
    assert last_body(httpx_mock) == {
        "tabell_id": 852,
        "api_versjon": 1,
        "variabler": ["*"],
        "sortBy": [],
        "filter": [clause.model_dump(mode="json")],
    }


async def test_search_rejects_a_mapping(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="DbhFilter"):
        await client.journals.search(filters={"Tidsskrift id": "478900"})
    assert not httpx_mock.get_requests()


async def test_search_rejects_paging(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.journals.search(page=2)
    with pytest.raises(ConfigurationError):
        await client.journals.search(page_size=10)
    assert not httpx_mock.get_requests()


async def test_get_turns_an_empty_answer_into_not_found(client, httpx_mock):
    httpx_mock.add_response(json=[])
    with pytest.raises(NotFoundError, match="999999"):
        await client.journals.get("999999")


async def test_first_returns_the_first_record_without_page_size(client, httpx_mock):
    httpx_mock.add_response(json=[journal_record()])
    journal = await client.journals.first()
    assert journal is not None
    assert journal.tidsskrift_id == "478900"

    httpx_mock.add_response(json=[])
    assert await client.journals.first() is None


async def test_a_204_zero_match_answer_reads_as_empty(client, httpx_mock):
    httpx_mock.add_response(status_code=204)
    page = await client.journals.search()
    assert page.results == []

    httpx_mock.add_response(status_code=204)
    assert await client.journals.exists("999999999") is False

    httpx_mock.add_response(status_code=204)
    with pytest.raises(NotFoundError, match="999999"):
        await client.journals.get("999999")


async def test_exists_uses_the_query_route(client, httpx_mock):
    httpx_mock.add_response(json=[journal_record()])
    assert await client.journals.exists("478900") is True
    httpx_mock.add_response(json=[])
    assert await client.publishers.exists("nobody") is False
    assert all(
        request.url.raw_path.decode() == "/api/krtabeller/hentJSONTabellData"
        for request in httpx_mock.get_requests()
    )


async def test_levels_resources_do_not_offer_get(client):
    with pytest.raises(ConfigurationError, match="get"):
        await client.journal_levels.get("478900")
    with pytest.raises(ConfigurationError, match="get"):
        await client.publisher_levels.get("4813")


async def test_count_is_unsupported(client):
    with pytest.raises(ConfigurationError, match="count"):
        await client.journals.count()


async def test_batch_get_is_disabled(client):
    with pytest.raises(ConfigurationError, match="batch"):
        await client.journals.batch_get(["478900"])


async def test_search_csv_posts_the_same_body_and_parses_rows(client, httpx_mock):
    body = (
        "#tabell_id: 851;\n#antall:  1;\n#returkode: 200;\n\n"
        '"Tidsskrift id";"Original tittel";"Sist endret";"Aktiv";"Online ISSN"\n'
        '"478900";"Insects";"Nov  2 2026  7:49AM";"1";"2075-4450"\n'
    )
    httpx_mock.add_response(
        text=body, headers={"content-type": "text/csv;charset=utf-8"}
    )
    records = [record async for record in client.journals.search_csv()]
    assert len(records) == 1
    assert records[0].tidsskrift_id == "478900"
    assert records[0].online_issn == "2075-4450"
    request = httpx_mock.get_requests()[-1]
    assert request.url.raw_path.decode() == "/api/krtabeller/hentCSVTabellData"
    assert last_body(httpx_mock)["filter"] == MATCH_ALL


async def test_download_csv_fetches_the_bulk_route(client, httpx_mock, tmp_path):
    httpx_mock.add_response(content=b"Forlag id\n4813\n")
    path = await client.publishers.download_csv(tmp_path / "bulk.csv")
    assert path.read_bytes() == b"Forlag id\n4813\n"
    request = httpx_mock.get_requests()[-1]
    assert request.url.raw_path.decode().split("?", 1)[0] == "/api/krtabeller/bulk-csv"
    assert dict(request.url.params) == {"rptNr": "850"}
    assert request.headers["accept"] == "text/csv, */*"
