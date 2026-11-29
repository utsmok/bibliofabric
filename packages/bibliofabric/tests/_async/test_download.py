"""Atomic file downloads through ``BaseApiClient.download``."""

from pathlib import Path

import pytest

from bibliofabric import BaseApiClient, NotFoundError

from .conftest import BASE_URL, FakeSettings, FakeUnwrapper


def _client() -> BaseApiClient:
    return BaseApiClient(
        base_url=BASE_URL,
        settings=FakeSettings(),
        unwrapper=FakeUnwrapper(),
    )


async def test_download_writes_body_and_creates_parent_directories(
    httpx_mock, tmp_path: Path
):
    httpx_mock.add_response(url=f"{BASE_URL}/export.csv", content=b"a,b\n1,2\n")
    client = _client()
    target = tmp_path / "nested" / "export.csv"
    try:
        assert await client.download("export.csv", target) == target
    finally:
        await client.aclose()
    assert target.read_bytes() == b"a,b\n1,2\n"
    assert [entry.name for entry in target.parent.iterdir()] == ["export.csv"]


async def test_download_error_keeps_existing_file_and_no_partial_file(
    httpx_mock, tmp_path: Path
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/table.zip", status_code=404, json={"message": "gone"}
    )
    client = _client()
    target = tmp_path / "table.zip"
    target.write_bytes(b"old")
    try:
        with pytest.raises(NotFoundError):
            await client.download("table.zip", target)
    finally:
        await client.aclose()
    assert target.read_bytes() == b"old"
    assert [entry.name for entry in tmp_path.iterdir()] == ["table.zip"]


async def test_download_follows_redirects_by_default(httpx_mock, tmp_path: Path):
    httpx_mock.add_response(
        url=f"{BASE_URL}/dump.zip",
        status_code=302,
        headers={"Location": f"{BASE_URL}/storage/dump.zip"},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/storage/dump.zip", content=b"zip")
    client = _client()
    try:
        await client.download("dump.zip", tmp_path / "dump.zip")
    finally:
        await client.aclose()
    assert (tmp_path / "dump.zip").read_bytes() == b"zip"
