"""dcdocid lookups through the documents resource (mocked)."""

import pytest

from bibliofabric import NotFoundError

from ..conftest import SEARCH_URL, load_fixture


def xml_response(httpx_mock, name: str):
    httpx_mock.add_response(
        content=load_fixture(name),
        headers={"content-type": "application/xml; charset=utf-8"},
    )


async def test_get_resolves_dcdocid_through_search(httpx_mock, client):
    xml_response(httpx_mock, "search_response.xml")
    record = await client.documents.get(
        "a3e98a979171fc179135968f2e5bbf5d7e8696f2ff964b6f02050bb479bcdf8b"
    )
    request = httpx_mock.get_requests()[0]
    assert request.url.params["func"] == "PerformSearch"
    assert request.url.params["query"] == (
        "dcdocid:a3e98a979171fc179135968f2e5bbf5d7e8696f2ff964b6f02050bb479bcdf8b"
    )
    assert request.url.params["hits"] == "1"
    assert record.id == (
        "a3e98a979171fc179135968f2e5bbf5d7e8696f2ff964b6f02050bb479bcdf8b"
    )
    assert record.title == (
        "10 years BASE: A contribution to the worldwide development of repositories"
    )


async def test_get_sends_fields(httpx_mock, client):
    xml_response(httpx_mock, "search_response.xml")
    await client.documents.get("a3e98a", select=["dctitle", "dcyear"])
    request = httpx_mock.get_requests()[0]
    assert request.url.params["fields"] == "dctitle,dcyear"
    assert request.url.params["query"] == "dcdocid:a3e98a"


async def test_get_unknown_id_raises_not_found(httpx_mock, client):
    xml_response(httpx_mock, "search_empty.xml")
    with pytest.raises(NotFoundError, match="dcdocid"):
        await client.documents.get("does-not-exist")


async def test_exists_is_false_on_empty_result(httpx_mock, client):
    xml_response(httpx_mock, "search_empty.xml")
    assert await client.documents.exists("does-not-exist") is False


async def test_exists_is_true_on_hit(httpx_mock, client):
    xml_response(httpx_mock, "search_response.xml")
    assert (
        await client.documents.exists(
            "a3e98a979171fc179135968f2e5bbf5d7e8696f2ff964b6f02050bb479bcdf8b"
        )
        is True
    )
    assert str(httpx_mock.get_requests()[0].url).startswith(SEARCH_URL)
