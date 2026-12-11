"""Tests for the ISSN-L route: member resolution and the table download."""

import pytest

from bibliofabric import NotFoundError

from ..conftest import load_json_fixture

RECORD_ONLINE = load_json_fixture("record_online_nature.json")
ISSN_L = load_json_fixture("issn_l_nature.json")
NOT_FOUND = load_json_fixture("error_404.json")
MEMBER = "1476-4687"
CLUSTER = "0028-0836"


def paths(httpx_mock) -> list[str]:
    return [request.url.path for request in httpx_mock.get_requests()]


async def test_get_resolves_a_member_issn_through_the_record_route(client, httpx_mock):
    """A member ISSN 404s on the ISSN-L route, then resolves via the record."""
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    httpx_mock.add_response(json=RECORD_ONLINE)
    httpx_mock.add_response(json=ISSN_L)
    record = await client.issn_l.get(MEMBER)
    assert record.issn_l == CLUSTER
    assert paths(httpx_mock) == [
        f"/resource/ISSN-L/{MEMBER}",
        f"/resource/ISSN/{MEMBER}",
        f"/resource/ISSN-L/{CLUSTER}",
    ]


async def test_get_sends_one_request_for_the_issn_l_value_itself(client, httpx_mock):
    httpx_mock.add_response(json=ISSN_L)
    record = await client.issn_l.get(CLUSTER)
    assert record.issn_l == CLUSTER
    assert paths(httpx_mock) == [f"/resource/ISSN-L/{CLUSTER}"]


async def test_exists_accepts_a_member_issn(client, httpx_mock):
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    httpx_mock.add_response(json=RECORD_ONLINE)
    httpx_mock.add_response(json=ISSN_L)
    assert await client.issn_l.exists(MEMBER) is True


async def test_unknown_issn_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    with pytest.raises(NotFoundError):
        await client.issn_l.get("1234-5679")
    assert paths(httpx_mock) == [
        "/resource/ISSN-L/1234-5679",
        "/resource/ISSN/1234-5679",
    ]


async def test_download_table_streams_the_zip(client, httpx_mock, tmp_path):
    payload = b"PK zip bytes"
    httpx_mock.add_response(
        content=payload, headers={"content-type": "application/zip"}
    )
    dest = tmp_path / "nested" / "issnltables.zip"
    result = await client.issn_l.download_table(dest)
    assert result == dest
    assert dest.read_bytes() == payload
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/public/issnltables.zip"
    assert request.headers["accept"] == "application/zip, */*"


async def test_download_table_replaces_an_existing_file(client, httpx_mock, tmp_path):
    dest = tmp_path / "issnltables.zip"
    dest.write_bytes(b"stale")
    httpx_mock.add_response(content=b"fresh")
    await client.issn_l.download_table(dest)
    assert dest.read_bytes() == b"fresh"
