"""A download whose stream breaks leaves no partial file behind."""

from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import httpx
import pytest

from bibliofabric import (
    BaseApiClient,
    BaseApiSettings,
    BaseApiSyncClient,
    NetworkError,
)

BASE_URL = "https://files.test"


class _Unwrapper:
    """Enough unwrapper for raw client calls; no JSON is parsed here."""

    def results(self, body: object) -> list[dict]:
        return []

    def item(self, body: object) -> dict:
        return {}

    def total(self, body: object) -> int | None:
        return None

    def next_cursor(self, body: object) -> str | None:
        return None

    def meta(self, body: object) -> dict:
        return {}


class _BrokenAsyncStream(httpx.AsyncByteStream):
    async def __aiter__(self) -> AsyncIterator[bytes]:
        yield b"partial"
        raise httpx.ReadError("connection reset mid-stream")


class _BrokenSyncStream(httpx.SyncByteStream):
    def __iter__(self) -> Iterator[bytes]:
        yield b"partial"
        raise httpx.ReadError("connection reset mid-stream")


def _settings() -> BaseApiSettings:
    return BaseApiSettings(_env_file=None, user_agent=None, follow_redirects=False)


async def test_async_download_discards_partial_file_when_the_stream_breaks(
    tmp_path: Path,
):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=_BrokenAsyncStream())

    http = httpx.AsyncClient(base_url=BASE_URL, transport=httpx.MockTransport(handler))
    client = BaseApiClient(
        base_url=BASE_URL,
        settings=_settings(),
        unwrapper=_Unwrapper(),
        http_client=http,
    )
    target = tmp_path / "dump.zip"
    try:
        with pytest.raises(NetworkError):
            await client.download("dump.zip", target)
    finally:
        await client.aclose()
        await http.aclose()
    assert not target.exists()
    assert list(tmp_path.iterdir()) == []


def test_sync_download_discards_partial_file_when_the_stream_breaks(
    tmp_path: Path,
):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=_BrokenSyncStream())

    http = httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(handler))
    client = BaseApiSyncClient(
        base_url=BASE_URL,
        settings=_settings(),
        unwrapper=_Unwrapper(),
        http_client=http,
    )
    target = tmp_path / "dump.zip"
    try:
        with pytest.raises(NetworkError):
            client.download("dump.zip", target)
    finally:
        client.close()
        http.close()
    assert not target.exists()
    assert list(tmp_path.iterdir()) == []


async def test_async_download_refuses_a_truncated_body(tmp_path: Path):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, content=b"partial", headers={"Content-Length": "100"}
        )

    http = httpx.AsyncClient(base_url=BASE_URL, transport=httpx.MockTransport(handler))
    client = BaseApiClient(
        base_url=BASE_URL,
        settings=_settings(),
        unwrapper=_Unwrapper(),
        http_client=http,
    )
    target = tmp_path / "dump.zip"
    try:
        with pytest.raises(NetworkError, match="received 7 of 100 bytes"):
            await client.download("dump.zip", target)
    finally:
        await client.aclose()
        await http.aclose()
    assert not target.exists()
    assert list(tmp_path.iterdir()) == []


def test_sync_download_keeps_a_complete_body(tmp_path: Path):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"complete", headers={"Content-Length": "8"})

    http = httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(handler))
    client = BaseApiSyncClient(
        base_url=BASE_URL,
        settings=_settings(),
        unwrapper=_Unwrapper(),
        http_client=http,
    )
    target = tmp_path / "dump.zip"
    try:
        assert client.download("dump.zip", target) == target
    finally:
        client.close()
        http.close()
    assert target.read_bytes() == b"complete"
    assert [path.name for path in tmp_path.iterdir()] == ["dump.zip"]
