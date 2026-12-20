"""Unit tests for bibliofabric.thoth."""

import json

import pytest

from bibliofabric.exceptions import APIError, ConfigurationError, NotFoundError
from bibliofabric.thoth import ThothClient, ThothSettings

SAMPLE_WORK = {
    "workId": "b5c810e1-c847-4553-a24e-9893164d9786",
    "fullTitle": "Open Book",
    "doi": "https://doi.org/10.53288/0370.1.00",
    "publicationDate": "2021-09-02",
    "workStatus": "ACTIVE",
    "workType": "MONOGRAPH",
    "license": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
    "imprint": {
        "imprintName": "Uitgeverij",
        "publisher": {"publisherId": "pub-1", "publisherName": "punctum books"},
    },
    "publications": [
        {"publicationId": "p-1", "publicationType": "PDF", "isbn": "978-1-953035-71-4"}
    ],
    "contributions": [{"fullName": "Author One", "contributionType": "AUTHOR"}],
}

SAMPLE_PUBLISHER = {
    "publisherId": "2b703604-29f4-4b54-8004-3727685d69c2",
    "publisherName": "adocs",
    "publisherShortname": None,
    "publisherUrl": "https://adocs.de/",
}


def _settings() -> ThothSettings:
    return ThothSettings(_env_file=None, max_retries=0)


async def test_books_search_and_count(httpx_mock):
    httpx_mock.add_response(method="POST", json={"data": {"books": [SAMPLE_WORK]}})
    httpx_mock.add_response(method="POST", json={"data": {"bookCount": 42}})
    async with ThothClient(settings=_settings()) as client:
        books = await client.books.search(filter="open", limit=1, license_is_open=True)
        total = await client.books.count(filter="open")
    assert len(books) == 1
    assert books[0].work_id == SAMPLE_WORK["workId"]
    assert books[0].imprint is not None
    assert books[0].imprint.publisher is not None
    assert books[0].imprint.publisher.publisher_name == "punctum books"
    assert total == 42
    body = json.loads(httpx_mock.get_requests()[0].content)
    assert body["variables"]["licenseIsOpen"] is True


async def test_get_by_doi_normalizes_and_raises_not_found(httpx_mock):
    httpx_mock.add_response(method="POST", json={"data": {"bookByDoi": SAMPLE_WORK}})
    httpx_mock.add_response(method="POST", json={"data": {"workByDoi": None}})
    async with ThothClient(settings=_settings()) as client:
        book = await client.books.get_by_doi("doi:10.53288/0370.1.00")
        assert book.full_title == "Open Book"
        with pytest.raises(NotFoundError):
            await client.works.get_by_doi("10.9999/missing")
        with pytest.raises(ConfigurationError):
            await client.works.get_by_doi("   ")
    assert (
        json.loads(httpx_mock.get_requests()[0].content)["variables"]["doi"]
        == "https://doi.org/10.53288/0370.1.00"
    )


async def test_missing_record_graphql_error_raises_not_found(httpx_mock):
    error_body = {
        "data": None,
        "errors": [
            {
                "message": "No record was found for the given ID.",
                "locations": [{"line": 1, "column": 21}],
                "path": ["workByDoi"],
            }
        ],
    }
    httpx_mock.add_response(method="POST", json=error_body)
    httpx_mock.add_response(method="POST", json=error_body)
    async with ThothClient(settings=_settings()) as client:
        with pytest.raises(NotFoundError):
            await client.works.get_by_doi("10.9999/missing")
        with pytest.raises(NotFoundError):
            await client.works.get("00000000-0000-0000-0000-000000000000")


async def test_publishers_and_graphql_errors(httpx_mock):
    httpx_mock.add_response(
        method="POST", json={"data": {"publishers": [SAMPLE_PUBLISHER]}}
    )
    httpx_mock.add_response(
        method="POST", json={"errors": [{"message": "syntax error"}]}
    )
    async with ThothClient(settings=_settings()) as client:
        pubs = await client.publishers.search(limit=1)
        assert pubs[0].publisher_name == "adocs"
        with pytest.raises(APIError, match="syntax error"):
            await client.graphql("{ invalid")
