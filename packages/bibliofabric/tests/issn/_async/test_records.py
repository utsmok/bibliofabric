"""Offline request-shape and parsing tests for the record routes."""

import io
import zipfile

import pytest

from bibliofabric.exceptions import ConfigurationError, NotFoundError, ValidationError
from bibliofabric.issn import IssnClient

from ..conftest import load_json_fixture

NATURE = load_json_fixture("record_print_nature.json")
ISSN_L = load_json_fixture("issn_l_nature.json")
NOT_FOUND = load_json_fixture("error_404.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def zip_bytes() -> bytes:
    """Build a minimal ISSN-L table zip like the public download."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("readme.txt", "readme")
        archive.writestr(
            "20261127.ISSN-to-ISSN-L.txt",
            "ISSN\tISSN-L\n0028-0836\t0028-0836\tta\n",
        )
    return buffer.getvalue()


async def test_get_record_parses_and_keeps_raw(client, httpx_mock):
    httpx_mock.add_response(json=NATURE)
    record = await client.records.get("0028-0836")
    assert record.issn == "0028-0836"
    assert record.raw == NATURE
    request = last_request(httpx_mock)
    assert request.url.path == "/resource/ISSN/0028-0836"
    assert request.headers["accept"] == "application/ld+json"


async def test_get_normalizes_compact_issn_in_path(client, httpx_mock):
    httpx_mock.add_response(json=NATURE)
    await client.records.get("00280836")
    assert last_request(httpx_mock).url.path == "/resource/ISSN/0028-0836"


async def test_invalid_issn_raises_without_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="valid ISSN"):
        await client.records.get("9999-9999")
    with pytest.raises(ConfigurationError, match="valid ISSN"):
        await client.records.get("garbage")
    assert not httpx_mock.get_requests()


async def test_select_is_rejected_without_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="field selection"):
        await client.records.get("0028-0836", select=["mainTitle"])
    assert not httpx_mock.get_requests()


async def test_get_issn_l_parses_cluster(client, httpx_mock):
    httpx_mock.add_response(json=ISSN_L)
    cluster = await client.issn_l.get("0028-0836")
    assert cluster.issn_l == "0028-0836"
    assert cluster.raw == ISSN_L
    assert last_request(httpx_mock).url.path == "/resource/ISSN-L/0028-0836"


async def test_get_issn_l_resolves_a_member_issn(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    httpx_mock.add_response(json=NATURE)
    httpx_mock.add_response(json=ISSN_L)
    cluster = await client.issn_l.get("1476-4687")
    assert cluster.issn_l == "0028-0836"
    assert [request.url.path for request in httpx_mock.get_requests()] == [
        "/resource/ISSN-L/1476-4687",
        "/resource/ISSN/1476-4687",
        "/resource/ISSN-L/0028-0836",
    ]


async def test_raw_issn_l_resolves_a_member_issn(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    httpx_mock.add_response(json=NATURE)
    httpx_mock.add_response(json=ISSN_L)
    assert await client.issn_l.raw("1476-4687") == ISSN_L


async def test_issn_l_exists_resolves_a_member_issn(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    httpx_mock.add_response(json=NATURE)
    httpx_mock.add_response(json=ISSN_L)
    assert await client.issn_l.exists("1476-4687") is True


async def test_issn_l_unregistered_issn_stays_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    with pytest.raises(NotFoundError):
        await client.issn_l.get("9999-9994")
    assert [request.url.path for request in httpx_mock.get_requests()] == [
        "/resource/ISSN-L/9999-9994",
        "/resource/ISSN/9999-9994",
    ]


async def test_issn_l_without_cluster_raises_not_found(client, httpx_mock):
    bare = {key: value for key, value in NATURE.items() if key != "identifiedBy"}
    bare["identifiedBy"] = {"#ISSN": NATURE["identifiedBy"]["#ISSN"]}
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    httpx_mock.add_response(json=bare)
    with pytest.raises(NotFoundError, match="no ISSN-L cluster"):
        await client.issn_l.get("0028-0836")


async def test_not_found_maps_to_not_found_error(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    with pytest.raises(NotFoundError):
        await client.records.get("9999-9994")
    with pytest.raises(NotFoundError):
        await client.issn_l.get("9999-9994")


async def test_exists_uses_get(client, httpx_mock):
    httpx_mock.add_response(json=NATURE)
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    assert await client.records.exists("0028-0836") is True
    assert await client.records.exists("9999-9994") is False


async def test_raw_returns_the_node_dict(client, httpx_mock):
    httpx_mock.add_response(json=NATURE)
    node = await client.records.raw("0028-0836")
    assert node == NATURE


async def test_base_url_override_points_elsewhere(httpx_mock, settings):
    httpx_mock.add_response(json=NATURE)
    async with IssnClient(settings=settings, base_url="http://portal.test") as alt:
        await alt.records.get("0028-0836")
    request = last_request(httpx_mock)
    assert request.url.path == "/resource/ISSN/0028-0836"
    assert request.url.host == "portal.test"


async def test_invalid_json_ld_raises_validation_error(client, httpx_mock):
    httpx_mock.add_response(json=["not", "a", "node"])
    with pytest.raises(ValidationError) as error:
        await client.records.get("0028-0836")
    assert error.value.response is not None
    assert error.value.response.status_code == 200
    assert error.value.request is not None


@pytest.mark.parametrize(
    "call",
    [
        lambda resource: resource.search("nature"),
        lambda resource: resource.iterate("nature"),
        lambda resource: resource.collect(),
        lambda resource: resource.first(),
        lambda resource: resource.count(),
    ],
)
async def test_unsupported_entry_points_raise_before_a_request(
    client, httpx_mock, call
):
    for resource in (client.records, client.issn_l):
        with pytest.raises(ConfigurationError, match="does not support"):
            await call(resource)
    assert not httpx_mock.get_requests()


async def test_download_table_streams_the_zip(client, httpx_mock, tmp_path):
    httpx_mock.add_response(content=zip_bytes())
    dest = tmp_path / "tables" / "issnltables.zip"
    path = await client.issn_l.download_table(dest)
    assert path == dest
    assert dest.read_bytes().startswith(b"PK")
    request = last_request(httpx_mock)
    assert request.url.host == "portal.issn.org"
    assert request.url.path == "/public/issnltables.zip"
    assert request.headers["accept"] == "application/zip, */*"


async def test_download_table_follows_base_url_override(httpx_mock, settings, tmp_path):
    httpx_mock.add_response(content=zip_bytes())
    dest = tmp_path / "issnltables.zip"
    async with IssnClient(settings=settings, base_url="http://portal.test") as alt:
        await alt.issn_l.download_table(dest)
    request = last_request(httpx_mock)
    assert request.url.host == "portal.test"
    assert request.url.path == "/public/issnltables.zip"
