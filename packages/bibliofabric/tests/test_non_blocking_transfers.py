"""Regression tests ensuring async file transfers never block the event loop."""

from __future__ import annotations

import asyncio
import gc
import hashlib
import sys
import time
from collections.abc import AsyncGenerator, AsyncIterator
from pathlib import Path
from typing import cast

import httpx
import pytest

from bibliofabric._async.client import _FileStream
from bibliofabric.clinicaltrials import ClinicalTrialsClient, ClinicalTrialsSettings
from bibliofabric.dspace import DspaceClient, DspaceFile, DspaceSettings
from bibliofabric.pmc import PmcClient, PmcSettings
from bibliofabric.sciencedatabank import (
    FileEntry,
    ScienceDataBankClient,
    ScienceDataBankSettings,
)
from bibliofabric.zenodo import ZenodoClient, ZenodoSettings


class _ChunkedAsyncStream(httpx.AsyncByteStream):
    """Yields ``total_bytes`` in ``chunk_size`` pieces without buffering all at once."""

    def __init__(self, chunk: bytes, count: int) -> None:
        self._chunk = chunk
        self._count = count

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for _ in range(self._count):
            yield self._chunk


async def _measure_event_loop_stall(coro, *, interval: float = 0.005) -> float:
    """Run ``coro`` alongside a 5 ms asyncio timer and return max stall in ms."""
    max_stall = 0.0
    ticks = 0
    done = asyncio.Event()

    async def watchdog() -> None:
        nonlocal max_stall, ticks
        last = time.perf_counter()
        while not done.is_set():
            await asyncio.sleep(interval)
            now = time.perf_counter()
            stall = (now - last) - interval
            max_stall = max(max_stall, stall)
            ticks += 1
            last = now

    task = asyncio.create_task(watchdog())
    try:
        await coro
    finally:
        done.set()
        await task
    return max_stall * 1000.0


async def test_pmc_download_verifies_checksum_in_single_pass_without_blocking(
    tmp_path: Path, monkeypatch
) -> None:
    chunk = b"P" * 262_144  # 256 KiB
    count = 32  # 8 MiB
    expected_md5 = hashlib.md5(chunk * count).hexdigest()

    real_open = Path.open
    read_opens: list[Path] = []

    def tracking_open(self: Path, mode: str = "r", *args, **kwargs):
        if "r" in mode and self.parent == tmp_path:
            read_opens.append(self)
        return real_open(self, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", tracking_open)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=_ChunkedAsyncStream(chunk, count))

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    settings = PmcSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_retries=0,
    )
    dest = tmp_path / "pmc.bin"
    url = f"s3://pmc-oa-opendata/PMC1.1/PMC1.1.bin?md5={expected_md5}"
    async with PmcClient(settings=settings, http_client=http) as client:
        stall_ms = await _measure_event_loop_stall(client.opendata.download(url, dest))
    await http.aclose()

    assert dest.stat().st_size == len(chunk) * count
    assert read_opens == []
    assert stall_ms < 50.0


async def test_sciencedb_download_verifies_checksum_in_single_pass_without_blocking(
    tmp_path: Path, monkeypatch
) -> None:
    chunk = b"S" * 262_144
    count = 32  # 8 MiB
    expected_md5 = hashlib.md5(chunk * count).hexdigest()

    real_open = Path.open
    read_opens: list[Path] = []

    def tracking_open(self: Path, mode: str = "r", *args, **kwargs):
        if "r" in mode and self.parent == tmp_path:
            read_opens.append(self)
        return real_open(self, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", tracking_open)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=_ChunkedAsyncStream(chunk, count))

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    settings = ScienceDataBankSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_retries=0,
    )
    entry = FileEntry.model_validate(
        {
            "id": "file-123",
            "datasetId": "ds-1",
            "version": "V1",
            "fileName": "data.bin",
            "path": "/V1/data.bin",
            "md5": expected_md5,
            "size": len(chunk) * count,
            "dir": False,
            "link": False,
        }
    )
    dest = tmp_path / "sciencedb.bin"
    async with ScienceDataBankClient(settings=settings, http_client=http) as client:
        stall_ms = await _measure_event_loop_stall(
            client.datasets.download(entry, dest)
        )
    await http.aclose()

    assert dest.stat().st_size == len(chunk) * count
    assert read_opens == []
    assert stall_ms < 50.0


async def test_dspace_download_verifies_checksum_in_single_pass_without_blocking(
    tmp_path: Path, monkeypatch
) -> None:
    chunk = b"D" * 262_144
    count = 32  # 8 MiB
    expected_md5 = hashlib.md5(chunk * count).hexdigest()

    real_open = Path.open
    read_opens: list[Path] = []

    def tracking_open(self: Path, mode: str = "r", *args, **kwargs):
        if "r" in mode and self.parent == tmp_path:
            read_opens.append(self)
        return real_open(self, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", tracking_open)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=_ChunkedAsyncStream(chunk, count))

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    settings = DspaceSettings(
        _env_file=None,
        base_url="https://dspace.test",
        max_requests_per_second=1_000_000.0,
        max_retries=0,
    )
    bitstream = DspaceFile.model_validate(
        {
            "uuid": "bitstream-1",
            "name": "file.bin",
            "checkSum": {"checkSumAlgorithm": "MD5", "value": expected_md5},
            "_links": {
                "content": {
                    "href": "https://dspace.test/server/api/core/bitstreams/bitstream-1/content"
                }
            },
        }
    )
    dest = tmp_path / "dspace.bin"
    async with DspaceClient(settings=settings, http_client=http) as client:
        stall_ms = await _measure_event_loop_stall(
            client.bitstreams.download(bitstream, dest, verify=True)
        )
    await http.aclose()

    assert dest.stat().st_size == len(chunk) * count
    assert read_opens == []
    assert stall_ms < 50.0


async def test_zenodo_upload_streams_without_blocking_event_loop(
    tmp_path: Path,
) -> None:
    file_path = tmp_path / "upload.bin"
    chunk = b"Z" * 262_144
    total_size = len(chunk) * 32  # 8 MiB
    with file_path.open("wb") as handle:
        for _ in range(32):
            handle.write(chunk)

    received_bytes = 0
    received_content_length: str | None = None

    class _StreamingUploadTransport(httpx.AsyncBaseTransport):
        async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
            nonlocal received_bytes, received_content_length
            received_content_length = request.headers.get("content-length")
            assert isinstance(request.stream, httpx.AsyncByteStream)
            async for part in request.stream:
                received_bytes += len(part)
            return httpx.Response(
                200,
                json={
                    "id": "file-1",
                    "filename": "upload.bin",
                    "filesize": received_bytes,
                    "checksum": "abc",
                },
            )

    http = httpx.AsyncClient(transport=_StreamingUploadTransport())
    settings = ZenodoSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_retries=0,
    )
    async with ZenodoClient(
        settings=settings, api_token="tok", http_client=http
    ) as client:
        stall_ms = await _measure_event_loop_stall(
            client.depositions.upload_file(
                12345,
                file_path,
                bucket_url="https://zenodo.org/api/files/bucket-abc",
            )
        )
    await http.aclose()

    assert received_bytes == total_size
    assert received_content_length == str(total_size)
    assert stall_ms < 50.0


async def test_clinicaltrials_download_csv_writes_pages_without_blocking_event_loop(
    tmp_path: Path,
) -> None:
    row = b"NCT00000001,Example Clinical Trial Study Title,Recruiting\n"
    page_chunk = row * 4096  # ~229 KiB
    chunks_per_page = 8  # ~1.8 MiB per page
    total_pages = 4
    page_index = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal page_index
        page_index += 1
        headers = (
            {"x-next-page-token": f"tok-{page_index}"}
            if page_index < total_pages
            else {}
        )
        return httpx.Response(
            200,
            headers=headers,
            stream=_ChunkedAsyncStream(page_chunk, chunks_per_page),
        )

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    settings = ClinicalTrialsSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_retries=0,
    )
    dest = tmp_path / "studies.csv"
    async with ClinicalTrialsClient(settings=settings, http_client=http) as client:
        stall_ms = await _measure_event_loop_stall(
            client.studies.download_csv(dest, query="cancer")
        )
    await http.aclose()

    assert dest.stat().st_size == len(page_chunk) * chunks_per_page * total_pages
    assert stall_ms < 50.0


def _open_fd_count() -> int:
    """Count this process's open descriptors via ``/proc/self/fd``."""
    return len(list(Path("/proc/self/fd").iterdir()))


async def test_file_stream_abandoned_mid_iteration_leaks_no_descriptor(
    tmp_path: Path,
) -> None:
    """A consumer that stops early must not leave the file handle open.

    httpx abandons request streams without closing them when a send fails
    mid-body, so the handle must close both on an explicit ``aclose()`` and
    when the generator is dropped for garbage collection.
    """
    if sys.platform != "linux":
        pytest.skip("descriptor counting needs /proc/self/fd")
    source = tmp_path / "abandoned.bin"
    source.write_bytes(b"a" * 196_608)  # three 64 KiB chunks
    baseline = _open_fd_count()

    stream = _FileStream(source)
    # ``__aiter__`` is declared ``AsyncIterator`` but is an async generator,
    # so its instance also carries ``aclose`` for the explicit abandonment.
    iterator = cast("AsyncGenerator[bytes, None]", stream.__aiter__())
    assert len(await iterator.__anext__()) == 65_536
    assert len(await iterator.__anext__()) == 65_536
    await iterator.aclose()
    assert _open_fd_count() == baseline

    stream = _FileStream(source)
    iterator = cast("AsyncGenerator[bytes, None]", stream.__aiter__())
    assert len(await iterator.__anext__()) == 65_536
    del iterator, stream
    gc.collect()
    for _ in range(200):
        if _open_fd_count() == baseline:
            break
        await asyncio.sleep(0.01)
    assert _open_fd_count() == baseline
