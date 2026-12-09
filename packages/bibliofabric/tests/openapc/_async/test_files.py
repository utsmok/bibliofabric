"""Downloads and archive reads through the files resource."""

from pathlib import Path

import pytest

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.openapc import OpenapcRelease
from bibliofabric.zenodo.models import ZenodoRecord

from ..conftest import (
    LATEST_VERSION,
    RECORD_ID,
    load_fixture,
    release_record,
    write_release_zip,
)


def release() -> OpenapcRelease:
    """The latest release as the files resource receives it."""
    return OpenapcRelease.from_zenodo(
        ZenodoRecord.model_validate(load_fixture("release_latest.json"))
    )


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


async def test_download_archive_streams_the_zip(client, httpx_mock, tmp_path: Path):
    httpx_mock.add_response(content=b"PK zip bytes")
    dest = tmp_path / "landing" / "openapc.zip"
    path = await client.files.download_archive(release(), dest)
    assert path == dest
    assert path.read_bytes() == b"PK zip bytes"
    expected = (
        f"/api/records/{RECORD_ID}/files/"
        f"OpenAPC%2Fopenapc-de-{LATEST_VERSION}.zip/content"
    )
    assert last_request(httpx_mock).url.raw_path.decode().split("?")[0] == expected


async def test_download_archive_needs_a_single_file(client, httpx_mock):
    multi = OpenapcRelease.from_zenodo(
        ZenodoRecord.model_validate(
            release_record(files=[{"key": "a.zip"}, {"key": "b.txt"}])
        )
    )
    with pytest.raises(ConfigurationError, match="individually"):
        await client.files.download_archive(multi, "out.zip")
    assert not httpx_mock.get_requests()


async def test_download_file_downloads_any_key(client, httpx_mock, tmp_path: Path):
    httpx_mock.add_response(content=b"extra")
    path = await client.files.download_file(release(), "README.txt", tmp_path / "r.txt")
    assert path.read_bytes() == b"extra"
    expected = f"/api/records/{RECORD_ID}/files/README.txt/content"
    assert last_request(httpx_mock).url.raw_path.decode().split("?")[0] == expected


async def test_open_archive_carries_the_release(client, tmp_path: Path):
    archive_path = write_release_zip(tmp_path / "release.zip")
    with client.files.open_archive(archive_path, release()) as archive:
        assert archive.version == LATEST_VERSION
        assert archive.member_name("bpc").endswith("/data/bpc.csv")


async def test_download_then_read_round_trip(client, httpx_mock, tmp_path: Path):
    archive_path = write_release_zip(tmp_path / "release.zip")
    httpx_mock.add_response(content=archive_path.read_bytes())
    path = await client.files.download_archive(release(), tmp_path / "down.zip")
    with client.files.open_archive(path, release()) as archive:
        assert archive.version == LATEST_VERSION
        rows = list(archive.iter_rows("contracts"))
    assert rows[0]["group_id"] == "IEEE2023"
